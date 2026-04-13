from openai import OpenAI
import pandas as pd
import json
import time

client = OpenAI(api_key="")

MAPEAMENTO_CATEGORIAS = {
    "Golpes Baseados em Relacionamento Romântico": "RELACIONAMENTO_ROMANTICO",
    "Golpes de Ganho Financeiro Ilusório": "GANHO_FINANCEIRO",
    "Ataques de Phishing e Roubo de Dados": "PHISHING",
    "Fraudes em Lojas Virtuais Falsas": "LOJA_FALSA",
    "Golpes de Desinformação Digital": "DESINFORMACAO"
}

LEIS_POR_CATEGORIA = {
    "RELACIONAMENTO_ROMANTICO": [
        "Art. 171 do Código Penal (Estelionato)",
        "Lei nº 14.155/2021 (Fraude Eletrônica)",
        "Art. 158 do Código Penal (Extorsão)",
        "Art. 218-C do Código Penal",
        "Lei Maria da Penha (Lei nº 11.340/2006)"
    ],
    "GANHO_FINANCEIRO": [
        "Art. 171 do Código Penal (Estelionato)",
        "Lei nº 14.155/2021 (Fraude Eletrônica)",
        "Art. 307 do Código Penal (Falsa Identidade)",
        "Código de Defesa do Consumidor (CDC)"
    ],
    "PHISHING": [
        "Art. 171 do Código Penal (Estelionato)",
        "Lei nº 14.155/2021 (Fraude Eletrônica)",
        "Art. 154-A do Código Penal (Lei Carolina Dieckmann)",
        "Lei nº 13.709/2018 (LGPD)"
    ],
    "LOJA_FALSA": [
        "Art. 171 do Código Penal (Estelionato)",
        "Lei nº 14.155/2021 (Fraude Eletrônica)",
        "Código de Defesa do Consumidor (CDC)",
        "Lei nº 13.709/2018 (LGPD)"
    ],
    "DESINFORMACAO": [
        "Art. 171 do Código Penal (Estelionato)"
    ]
}


def gerar_campos(mensagem, categoria_original):
    try:
        categoria_modelo = MAPEAMENTO_CATEGORIAS.get(categoria_original, "")
        leis_categoria = LEIS_POR_CATEGORIA.get(categoria_modelo, [])

        response = client.chat.completions.create(
            model="gpt-5",
            messages=[
                {
                    "role": "system",
                    "content": f"""
Você é um especialista em golpes digitais no Brasil.

Categoria: {categoria_original}

Contexto da categoria:
{categoria_modelo}

LEIS PERMITIDAS PARA ESSA CATEGORIA:
{chr(10).join(leis_categoria)}

REGRAS:
- A legislação NÃO é obrigatória.
- Use apenas as leis acima.
- Se nenhuma se aplicar, retorne lista vazia.
- Não invente leis.

TAREFA:
Analise a mensagem e gere:

- motivo (explicando com base no texto)
- acao_recomendada (objetiva)
- legislacao (lista ou vazia)

Responda apenas em JSON válido.
"""
                },
                {
                    "role": "user",
                    "content": f"Mensagem: {mensagem}"
                }
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "analise_golpe",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "properties": {
                            "motivo": {"type": "string"},
                            "acao_recomendada": {"type": "string"},
                            "legislacao": {
                                "type": "array",
                                "items": {
                                    "type": "string",
                                    "enum": leis_categoria if leis_categoria else ["SEM_LEI"]
                                }
                            }
                        },
                        "required": ["motivo", "acao_recomendada", "legislacao"],
                        "additionalProperties": False
                    }
                }
            }
        )

        content = response.choices[0].message.content

        try:
            return json.loads(content)
        except:
            print("Erro de JSON:", content)
            return {
                "motivo": "",
                "acao_recomendada": "",
                "legislacao": []
            }

    except Exception as e:
        print(f"Erro na mensagem: {mensagem[:50]}... -> {e}")
        return {
            "motivo": "",
            "acao_recomendada": "",
            "legislacao": []
        }

df = pd.read_excel("dataset_treinamento.xlsx")

for col in ["Motivo", "Ação Recomendada", "Legislação"]:
    if col not in df.columns:
        df[col] = ""
    df[col] = df[col].astype("object")

for i, row in df.iterrows():
    print(f"Processando linha {i}...")

    resultado = gerar_campos(row["Mensagem"], row["Categoria"])

    df.at[i, "Motivo"] = resultado["motivo"]
    df.at[i, "Ação Recomendada"] = resultado["acao_recomendada"]
    df.at[i, "Legislação"] = ", ".join(resultado["legislacao"])

    if i % 3 == 0:
        df.to_excel(f"backup_parcial_{i}.xlsx", index=False)
        print("Backup salvo")

    time.sleep(1)

df.to_excel("dataset_preenchido.xlsx", index=False)

print("Finalizado!")