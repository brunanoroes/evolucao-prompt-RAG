from openai import OpenAI
import os
import pandas as pd
import json
import time
from base_conhecimento import BASE_CONHECIMENTO, montar_prompt

# ── CONFIGURAÇÃO ──────────────────────────────────────────────────────────────

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

ARQUIVO_ENTRADA  = "BrScamsFacebook.xlsx"
ARQUIVO_SAIDA    = "dataset_teste_rag.xlsx"
N_POR_GRUPO      = 5           # exemplos por combinação (Categoria x Dataset)
SCORE_SIMULADO   = 0.92        # score fixo (BERTimbau já classificou)
BACKUP_A_CADA    = 5           # salva backup parcial a cada N linhas
MODEL            = "gpt-4o"    # troque para o modelo que preferir


# ── LEIS PERMITIDAS POR CATEGORIA (para validação) ────────────────────────────
# Extraídas automaticamente da BASE_CONHECIMENTO para evitar duplicação.

LEIS_PERMITIDAS: dict[str, set[str]] = {
    categoria: {lei["nome"] for lei in dados["leis"]}
    for categoria, dados in BASE_CONHECIMENTO.items()
}


# ── VALIDAÇÃO DE LEIS ─────────────────────────────────────────────────────────

def validar_leis(base_legal_texto: str, categoria: str) -> tuple[str, bool]:
    """
    Verifica se as leis mencionadas em Base_Legal pertencem ao conjunto
    permitido para a categoria.

    Estratégia: para cada lei permitida, checa se algum trecho identificador
    dela aparece no texto retornado pelo modelo (busca parcial case-insensitive).
    Leis não reconhecidas são removidas; o campo fica em branco se nenhuma sobrar.

    Retorna:
        (base_legal_limpa, houve_lei_invalida)
    """
    permitidas = LEIS_PERMITIDAS.get(categoria, set())

    if not permitidas:
        # categoria Seguro — não tem leis, qualquer coisa é inválida
        tem_invalida = bool(base_legal_texto.strip())
        return ("", tem_invalida)

    leis_validas_encontradas = []
    for lei in permitidas:
        # usa o nome completo como âncora de busca parcial
        if lei.lower() in base_legal_texto.lower():
            leis_validas_encontradas.append(lei)

    houve_invalida = len(leis_validas_encontradas) == 0 and bool(base_legal_texto.strip())
    base_legal_limpa = "; ".join(leis_validas_encontradas) if leis_validas_encontradas else ""

    return (base_legal_limpa, houve_invalida)


# ── CHAMADA À OPENAI ──────────────────────────────────────────────────────────

def analisar_mensagem(mensagem: str, categoria: str, score: float) -> dict:
    """
    Monta o prompt RAG e chama a OpenAI Responses API com Structured Outputs.
    Retorna o dicionário com os campos gerados, já com leis validadas.
    """
    resultado_vazio = {
        "Motivo": "",
        "Base_Legal": "",
        "Acoes_Recomendadas": "",
        "Lei_Invalida_Detectada": False,
        "Erro": "",
    }

    try:
        messages = montar_prompt(mensagem, categoria, score)

        # Schema JSON estrito para Structured Outputs
        schema = {
            "type": "json_schema",
            "json_schema": {
                "name": "resultado_analise",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "Categoria":          {"type": "string"},
                        "Motivo":             {"type": "string"},
                        "Base_Legal":         {"type": "string"},
                        "Acoes_Recomendadas": {"type": "string"},
                    },
                    "required": ["Categoria", "Motivo", "Base_Legal", "Acoes_Recomendadas"],
                    "additionalProperties": False,
                },
            },
        }

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            response_format=schema,
        )

        content = response.choices[0].message.content
        parsed  = json.loads(content)

        # Validação de leis
        base_legal_raw   = parsed.get("Base_Legal", "")
        base_legal_limpa, houve_invalida = validar_leis(base_legal_raw, categoria)

        return {
            "Motivo":                  parsed.get("Motivo", ""),
            "Base_Legal":              base_legal_limpa,
            "Acoes_Recomendadas":      parsed.get("Acoes_Recomendadas", ""),
            "Lei_Invalida_Detectada":  houve_invalida,
            "Erro":                    "",
        }

    except json.JSONDecodeError as e:
        print(f"  [ERRO JSON] {e}")
        return {**resultado_vazio, "Erro": f"JSONDecodeError: {e}"}

    except Exception as e:
        print(f"  [ERRO API] {e}")
        return {**resultado_vazio, "Erro": str(e)}


# ── PIPELINE PRINCIPAL ────────────────────────────────────────────────────────

def main():
    # 1. Carrega dataset e sorteia N_POR_GRUPO exemplos por (Categoria x Dataset)
    print(f"Carregando {ARQUIVO_ENTRADA}...")
    df_full = pd.read_excel(ARQUIVO_ENTRADA)

    colunas_necessarias = {"Mensagem", "Categoria", "Dataset"}
    if not colunas_necessarias.issubset(df_full.columns):
        raise ValueError(f"O dataset precisa ter as colunas: {colunas_necessarias}")

    # Remove linhas sem mensagem, categoria ou dataset
    df_full = df_full.dropna(subset=["Mensagem", "Categoria", "Dataset"])
    df_full = df_full[df_full["Mensagem"].str.strip() != ""]

    # Amostragem: N_POR_GRUPO exemplos por combinação (Categoria x Dataset)
    amostras = []
    grupos = df_full.groupby(["Categoria", "Dataset"])
    for (cat, ds), subset in grupos:
        n = min(N_POR_GRUPO, len(subset))
        amostras.append(subset.sample(n=n, random_state=42))

    df = pd.concat(amostras).reset_index(drop=True)
    total_grupos = len(grupos)
    print(f"Grupos (Categoria x Dataset): {total_grupos}")
    print(f"Total de exemplos a processar: {len(df)}  ({N_POR_GRUPO} por grupo)\n")
    print(df.groupby(["Categoria", "Dataset"]).size().to_string())
    print()

    # 2. Prepara colunas de saída
    for col in ["Motivo", "Base_Legal", "Acoes_Recomendadas", "Erro"]:
        df[col] = ""
    df["Lei_Invalida_Detectada"] = False

    # 3. Processa cada linha
    invalidas_total = 0

    for i, row in df.iterrows():
        mensagem  = str(row["Mensagem"])
        categoria = str(row["Categoria"])

        dataset   = str(row["Dataset"])
        print(f"[{i+1:02d}/{len(df)}] {categoria[:30]:<30} | {dataset:<10} | {mensagem[:40]}...")

        resultado = analisar_mensagem(mensagem, categoria, SCORE_SIMULADO)

        df.at[i, "Motivo"]                 = resultado["Motivo"]
        df.at[i, "Base_Legal"]             = resultado["Base_Legal"]
        df.at[i, "Acoes_Recomendadas"]     = resultado["Acoes_Recomendadas"]
        df.at[i, "Lei_Invalida_Detectada"] = resultado["Lei_Invalida_Detectada"]
        df.at[i, "Erro"]                   = resultado["Erro"]

        if resultado["Lei_Invalida_Detectada"]:
            invalidas_total += 1
            print(f"  ⚠ Lei inválida detectada — campo Base_Legal deixado em branco.")

        if resultado["Erro"]:
            print(f"  ✗ Erro: {resultado['Erro']}")

        # Backup parcial
        if (i + 1) % BACKUP_A_CADA == 0:
            backup_path = f"backup_rag_{i+1}.xlsx"
            df.to_excel(backup_path, index=False)
            print(f"  → Backup salvo: {backup_path}")

        time.sleep(1)  # respeita rate limit

    # 4. Salva resultado final
    df.to_excel(ARQUIVO_SAIDA, index=False)

    # 5. Resumo
    erros_total = (df["Erro"] != "").sum()
    print("\n" + "=" * 60)
    print(f"Concluído! {len(df)} exemplos processados.")
    print(f"  Leis inválidas detectadas : {invalidas_total}")
    print(f"  Erros de API/JSON         : {erros_total}")
    print(f"  Arquivo salvo             : {ARQUIVO_SAIDA}")
    print("=" * 60)


if __name__ == "__main__":
    main()