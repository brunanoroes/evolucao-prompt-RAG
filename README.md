# evolucao-prompt-RAG — Evolução do Pipeline de Engenharia de Prompt e RAG Jurídico

**Artigo relacionado:** *VeritaPlugin: Uma Extensão de Navegador para Detecção Semântica de Fraudes no Facebook* — Universidade Federal Fluminense (UFF)

**Resumo do artigo.** A Engenharia Social em redes sociais explora vulnerabilidades para
iludir usuários, tornando defesas técnicas tradicionais insuficientes. Este trabalho
apresenta o VeritaPlugin, uma extensão de navegador que detecta fraudes no Facebook por
meio de um pipeline híbrido BERTimbau, RAG determinístico e GPT-4o. A arquitetura opera em
conformidade com a LGPD e o resultado apresenta ao usuário a categoria do golpe,
enquadramento legal e ações recomendadas. Para calibração, foi construído e disponibilizado
o dataset BrScamsFacebook, com 450 instâncias de golpes reais do contexto brasileiro. Na
avaliação técnica, o classificador obteve F1-macro de 0,763 ± 0,034 na validação cruzada
k=5, superando o baseline.

**Resumo do artefato.** Este repositório documenta e torna reproduzível a **evolução em
três versões** do pipeline de Engenharia de Prompt e RAG (*Retrieval-Augmented
Generation*) jurídico utilizado pelo **VeritaPlugin**. O problema atacado é a
**alucinação de dispositivos legais**: um LLM consultado diretamente gera citações
jurídicas plausíveis e inexistentes, e uma lei inventada apresentada a uma vítima é pior
do que nenhuma lei — pode orientar o registro de um boletim de ocorrência com dispositivos
que não existem. A solução adotada restringe o espaço de resposta do modelo, injetando no
prompt uma base de conhecimento jurídica curada por categoria de golpe e validando, na
saída, toda citação legal produzida. O repositório contém as três versões do pipeline
lado a lado (V1: chamada direta ao LLM; V2: primeira implementação RAG; V3: RAG aprimorado
— versão de produção), com seus respectivos scripts, bases de conhecimento e datasets de
saída, permitindo comparação direta entre elas.

**Artefato principal:** [VeritaPlugin](https://github.com/brunanoroes/VeritaPlugin)
**Autora:** Bruna Norões — brunanoroes@id.uff.br

> [!WARNING]
> **Chaves de API.** Os arquivos `pipeline_rag.py` das versões V2 e V3 originalmente
> continham uma chave da OpenAI *hardcoded*. Ela foi substituída por
> `os.getenv("OPENAI_API_KEY")` e **revogada**. Defina a variável de ambiente
> `OPENAI_API_KEY` com sua própria chave antes de executar.

---

# Estrutura do readme.md

Este README segue os requisitos mínimos do Comitê Técnico de Artefatos do SBSeg 2026:

| Seção | Conteúdo |
|---|---|
| **Título projeto** | Identificação do artefato, vínculo com o artigo e resumo |
| **Estrutura do readme.md** | Esta seção — mapa do documento e organização do repositório |
| **Selos Considerados** | Selos pleiteados na avaliação |
| **Informações básicas** | Ambiente de execução, arquitetura do pipeline e evolução das versões |
| **Dependências** | Versões de linguagem, bibliotecas e recursos de terceiros |
| **Preocupações com segurança** | Riscos para o avaliador, incluindo custo de API |
| **Instalação** | Passo a passo para obter e preparar o ambiente |
| **Teste mínimo** | Execução mínima, com custo controlado |
| **Experimentos** | Reprodução das reivindicações do artigo |
| **LICENSE** | Licença do artefato |

## Organização do repositório

```
evolucao-prompt-RAG/
│
├── analisando-resultados-v1/     # V1 — Anotação do dataset de treinamento
│   ├── annotate_dataset.py       #   Chamada direta ao LLM (sem RAG)
│   ├── dataset_treinamento.xlsx  #   Entrada: mensagens e categorias
│   └── dataset_preenchido.xlsx   #   Saída anotada (rótulos do BERTimbau)
│
├── analisando-resultados-v2/     # V2 — Primeira implementação RAG
│   ├── base_conhecimento.py      #   BASE_CONHECIMENTO + montar_prompt()
│   ├── pipeline_rag.py           #   Validação de leis por substring simples
│   ├── BrScamsFacebook.xlsx      #   Entrada
│   └── dataset_teste_rag.xlsx    #   Saída
│
├── analisando-resultados-v3/     # V3 — RAG aprimorado (versão de produção)
│   ├── base_conhecimento.py      #   Base expandida + system prompt com princípios
│   ├── pipeline_rag.py           #   Sanitização, token-matching e retomada de backup
│   ├── BrScamsFacebook.xlsx      #   Entrada
│   └── dataset_teste_rag.xlsx    #   Saída
│
├── LICENSE
└── README.md
```

> Os arquivos `dataset_teste_rag.xlsx` das três versões **já estão versionados**. O
> avaliador pode comparar as saídas de V2 e V3 sem executar nenhuma chamada de API — e
> portanto **sem custo**.

---

# Selos Considerados

Os selos considerados são: **Artefatos Disponíveis (SeloD)** e **Artefatos Funcionais
(SeloF)**.

| Selo | Onde é atendido neste README |
|---|---|
| **Disponíveis (D)** | Repositório público e estável no GitHub, com este README e licença MIT |
| **Funcionais (F)** | Seções *Dependências* (com versões), *Informações básicas* (ambiente), *Instalação* e *Teste mínimo* |

> Este repositório sustenta a **Reivindicação #3** do artefato principal
> [VeritaPlugin](https://github.com/brunanoroes/VeritaPlugin), que pleiteia os quatro
> selos.

---

# Informações básicas

## Ambiente de execução

| Item | Especificação |
|---|---|
| Sistema operacional | Windows 11 (também validado em Ubuntu 22.04 LTS) |
| Python | 3.10.x |
| LLM de análise (V2, V3) | `gpt-4o`, via API da OpenAI |
| LLM de anotação (V1) | `gpt-5`, via API da OpenAI |
| Rede | Necessária — todas as versões chamam a API da OpenAI |
| GPU | Não necessária |

## Requisitos de hardware

| Recurso | Mínimo |
|---|---|
| CPU | 2 núcleos x86-64 |
| RAM | 1 GB |
| Disco | 100 MB |
| GPU | Não necessária |

O custo computacional é desprezível: o trabalho pesado ocorre nos servidores da OpenAI. O
fator limitante é o **tempo de rede** e o **custo por token**.

## Arquitetura do pipeline

```
  Postagem do Facebook (BrScamsFacebook.xlsx)
          │
          ▼
  ┌──────────────────────┐
  │  Categoria + score    │  ← na produção vem do BERTimbau; nos scripts deste
  │                       │    repositório o score é simulado (SCORE_SIMULADO)
  └──────────────────────┘
          │
          ▼
  ┌──────────────────────┐
  │  BASE_CONHECIMENTO   │  ← RECUPERAÇÃO: conhecimento jurídico curado por
  │  (base_conhecimento  │    categoria — definição, modus operandi, leis
  │       .py)           │    aplicáveis, análise e ações recomendadas
  └──────────────────────┘
          │  contexto injetado
          ▼
  ┌──────────────────────┐
  │  montar_prompt()     │  ← ENGENHARIA DE PROMPT: system prompt + user prompt
  └──────────────────────┘
          │
          ▼
  ┌──────────────────────┐
  │      GPT-4o          │  ← GERAÇÃO restrita, com Structured Outputs
  │  (JSON Schema)       │    (JSON Schema no response_format)
  └──────────────────────┘
          │  JSON bruto
          ▼
  ┌──────────────────────┐
  │  validar_leis()      │  ← VALIDAÇÃO: descarta qualquer dispositivo legal que
  │                      │    não pertença à base daquela categoria
  └──────────────────────┘
          │
          ▼
  Categoria, Motivo, Base_Legal, Acoes_Recomendadas → dataset_teste_rag.xlsx
```

## Evolução das versões

| Característica | V1 | V2 | V3 |
|---|---|---|---|
| **Abordagem** | Chamada direta de API | RAG estruturado | RAG aprimorado |
| **Base de conhecimento** | Lista de leis *hardcoded* por categoria | `BASE_CONHECIMENTO` com definição, modus operandi, leis, análise e ações | Idem V2 + LGPD para desinformação e Arts. 138–140 CP |
| **Modelo LLM** | GPT-5 | GPT-4o | GPT-4o |
| **Injeção de contexto** | Não | Sim, via `montar_prompt()` | Sim + system prompt com princípios jurídicos |
| **Validação de leis** | Nenhuma | Substring simples | Tokenização robusta (nº da lei, artigo, siglas) |
| **Saída estruturada** | JSON Schema | JSON Schema | JSON Schema |
| **Sanitização de texto** | Não | Não | Sim (remove caracteres de controle, p/ compatibilidade XLSX) |
| **Recuperação de falhas** | Backup a cada 3 linhas | Backup a cada 5 linhas | Retomada automática do backup mais recente |
| **Categoria "Seguro"** | Não contemplada | Contemplada (sem leis aplicáveis) | Contemplada (sem leis aplicáveis) |

### As três melhorias de V2 para V3

**1. Expansão da base jurídica.** Na V2, a categoria *Golpes de Desinformação Digital*
contava apenas com o Art. 171 CP. Dois casos não eram cobertos: bots que coletam dados
pessoais para disseminar desinformação (→ **LGPD, Lei nº 13.709/2018**) e fake news que
difamam pessoa identificável (→ **Arts. 138–140 CP**). Trata-se de decisão de análise
jurídica substantiva, não de mudança técnica.

**2. Reconhecimento de leis por tokenização.** A V2 validava por substring simples:

```python
# V2 — falha quando o GPT reformula o nome da lei
if lei.lower() in texto_gerado.lower():
    ...
```

O GPT-4o frequentemente abrevia (escreve `"Art. 171"` em vez de `"Art. 171 do Código Penal
(Estelionato)"`), fazendo a validação **remover leis válidas**. A V3 introduziu
`_tokens_da_lei()`, que extrai múltiplos identificadores por lei — número da lei, número
do artigo e siglas conhecidas:

```python
# V3 — reconhece "Art. 171", "artigo 171", "14.155/2021", "LGPD", "CDC"...
def _tokens_da_lei(nome_lei: str) -> list[str]:
    tokens = [nome_lei.lower()]
    # extrai número de lei, número de artigo, siglas conhecidas...
```

**3. System prompt com princípios jurídicos rígidos.**

| Aspecto | V2 | V3 |
|---|---|---|
| Princípio de categoria | Não especificado | `PREMISSA FUNDAMENTAL — CATEGORIA É VERDADE ABSOLUTA` (impede o modelo de questionar a classificação do BERTimbau e desviar a análise) |
| Política de incerteza | `"Não invente leis"` | `"Prefira o falso negativo ao falso positivo"` (omitir a lei se não houver evidência clara, em vez de citá-la por precaução) |
| Limiares por lei | Não especificados | `"Art. 307 exige impersonação explícita"`, `"Art. 158 exige ameaça explícita"`, `"Arts. 138-140 exigem atribuição de fato falso a pessoa identificável"` |

## Categorias e base jurídica

| Categoria | Leis cobertas |
|---|---|
| Golpes de Ganho Financeiro Ilusório | Art. 171 CP, Lei 14.155/2021, Art. 307 CP, CDC |
| Golpes de Desinformação Digital | Art. 171 CP, LGPD (Lei 13.709/2018)\*, Arts. 138–140 CP\* |
| Fraudes em Lojas Virtuais Falsas | Art. 171 CP, Lei 14.155/2021, CDC, LGPD |
| Ataques de Phishing e Roubo de Dados | Art. 171 CP, Lei 14.155/2021, Art. 154-A CP (Lei Carolina Dieckmann), LGPD |
| Golpes Baseados em Relacionamento | Art. 171 CP, Lei 14.155/2021, Art. 158 CP, Art. 218-C CP, Lei Maria da Penha |
| Seguro | Nenhuma (conteúdo legítimo) |

*\* Adicionadas na V3.*

## Parâmetros configuráveis

No topo de cada `pipeline_rag.py`:

| Constante | Descrição | Padrão |
|---|---|---|
| `N_POR_GRUPO` | Exemplos por combinação (Categoria × Dataset de origem) | `5` |
| `BACKUP_A_CADA` | Frequência de salvamento de backup, em linhas | `5` |
| `MODEL` | Modelo GPT utilizado | `"gpt-4o"` |
| `SCORE_SIMULADO` | Score de confiança do BERTimbau, simulado | `0.92` |

---

# Dependências

## Linguagem e runtime

| Dependência | Versão |
|---|---|
| Python | 3.10+ (o código usa a sintaxe `list[str]`, introduzida no 3.9) |
| pip | 22+ |

## Bibliotecas Python

| Biblioteca | Versão testada | Finalidade |
|---|---|---|
| `openai` | 1.40+ | Cliente da API, com suporte a Structured Outputs (`response_format`) |
| `pandas` | 2.x | Leitura e escrita dos datasets |
| `openpyxl` | 3.1.x | Engine de leitura/escrita de arquivos `.xlsx` |

## Recursos de terceiros

| Recurso | Como obter | Custo |
|---|---|---|
| **Chave de API da OpenAI** | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) — requer conta e crédito | ≈ US$ 0,01 por mensagem analisada (`gpt-4o`) |

A chave é o **único recurso com restrição de acesso**. Requer acesso ao modelo `gpt-4o`
(V2 e V3); o `gpt-5` é usado apenas pela V1, que não precisa ser reexecutada — sua saída
já está versionada.

> Caso o Comitê Técnico de Artefatos prefira não utilizar chave própria, uma chave
> temporária com crédito limitado pode ser fornecida através do apêndice privado submetido
> no HotCRP.

## Dataset

| Dataset | Instâncias | Origem |
|---|---|---|
| **BrScamsFacebook** | 450 (75 por categoria) | Incluído em cada pasta de versão; também no [Kaggle](https://www.kaggle.com/datasets/brunaassisgt/brscamsfacebook) |

---

# Preocupações com segurança

A execução deste artefato **não oferece risco à máquina do avaliador**: os scripts leem
planilhas locais, fazem chamadas HTTPS à API da OpenAI e escrevem arquivos `.xlsx` no
próprio diretório. Não há privilégios administrativos nem execução de código de terceiros.
Os pontos abaixo, contudo, merecem atenção.

## 1. Custo financeiro da API

**Este é o principal risco para o avaliador.** Cada linha processada gera uma chamada ao
`gpt-4o`, com custo aproximado de **US$ 0,01**. Com o padrão `N_POR_GRUPO = 5`, uma
execução completa processa cerca de 30 mensagens (≈ US$ 0,30). Recomenda-se:

- Utilizar uma **chave dedicada, com limite de gasto configurado** no painel da OpenAI
- Executar primeiro o *teste mínimo* desta documentação, que reduz `N_POR_GRUPO` para 1
- Revogar a chave ao fim da avaliação

## 2. Chave de API exposta no histórico do Git

As versões V2 e V3 originalmente continham uma chave da OpenAI *hardcoded* no código. A
chave foi **substituída por leitura de variável de ambiente e revogada junto à OpenAI**,
mas permanece visível no histórico de commits do repositório. Ela **não é mais válida**.
Este incidente está registrado aqui por transparência: nunca faça commit de chaves de API
em repositórios públicos.

## 3. Conteúdo do dataset

`BrScamsFacebook.xlsx` contém **textos reais de golpes**, incluindo links maliciosos e
números de telefone. **Não acesse os links nem entre em contato com os números** presentes
nos dados.

## 4. Escopo do resultado

As análises jurídicas geradas são produto de um protótipo de pesquisa e **não substituem
orientação jurídica profissional**. O mecanismo de validação reduz, mas não elimina em
absoluto, a possibilidade de citação inadequada.

---

# Instalação

Tempo total: aproximadamente **3 minutos**.

## Passo 1 — Obter o repositório

```bash
git clone https://github.com/brunanoroes/evolucao-prompt-RAG.git
cd evolucao-prompt-RAG
```

## Passo 2 — Criar o ambiente virtual

Linux/macOS:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows (PowerShell):
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

## Passo 3 — Instalar as dependências

```bash
pip install openai pandas openpyxl
```

> Tempo esperado: 1–2 minutos. Espaço em disco: ≈ 80 MB.

## Passo 4 — Configurar a chave da OpenAI

Linux/macOS:
```bash
export OPENAI_API_KEY="sk-sua-chave-aqui"
```

Windows (PowerShell):
```powershell
$env:OPENAI_API_KEY="sk-sua-chave-aqui"
```

Windows (CMD):
```cmd
set OPENAI_API_KEY=sk-sua-chave-aqui
```

## Passo 5 — Verificar a instalação

```bash
python -c "import openai, pandas, openpyxl, os; print('libs ok'); print('chave ok' if os.getenv('OPENAI_API_KEY') else 'CHAVE AUSENTE')"
```

Saída esperada:
```
libs ok
chave ok
```

Ao final deste passo o ambiente está pronto para executar os pipelines.

---

# Teste mínimo

O teste mínimo é dividido em duas partes: o **Teste A** verifica o funcionamento do
pipeline com **custo inferior a US$ 0,10**, e o **Teste B** verifica a reivindicação
central **sem custo algum**, usando os resultados já versionados.

## Teste A — Executar o pipeline V3 com custo reduzido (≈ 3 minutos, ≈ US$ 0,06)

**A.1 — Reduzir o número de exemplos.** Abra `analisando-resultados-v3/pipeline_rag.py` e
altere a constante no topo do arquivo:

```python
N_POR_GRUPO = 1      # padrão: 5 — reduz de ~30 para ~6 chamadas de API
```

**A.2 — Executar:**
```bash
cd analisando-resultados-v3
python pipeline_rag.py
```

**Resultado esperado:** o script imprime o progresso linha a linha e gera
`dataset_teste_rag.xlsx` com uma linha por categoria e as colunas `Categoria`, `Motivo`,
`Base_Legal` e `Acoes_Recomendadas`, todas preenchidas em português.

**Verificação:** confronte a coluna `Base_Legal` de cada linha com a tabela *Categorias e
base jurídica* desta documentação. **Nenhum dispositivo fora da lista da respectiva
categoria deve aparecer**, e a linha de categoria `Seguro` deve ter `Base_Legal` vazia.
Este é o comportamento central do artefato.

> Recursos: < 1 GB de RAM, ≈ 6 chamadas de API. Custo: ≈ US$ 0,06.
> **Restaure `N_POR_GRUPO = 5` antes de executar os experimentos completos.**

## Teste B — Comparação V2 × V3 sem custo (≈ 5 minutos, US$ 0,00)

As saídas de ambas as versões já estão versionadas. Para compará-las:

```bash
python - <<'PY'
import pandas as pd
v2 = pd.read_excel("analisando-resultados-v2/dataset_teste_rag.xlsx")
v3 = pd.read_excel("analisando-resultados-v3/dataset_teste_rag.xlsx")
for nome, df in (("V2", v2), ("V3", v3)):
    print(f"\n===== {nome} — {len(df)} linhas =====")
    print(df.groupby("Categoria")["Base_Legal"].apply(
        lambda s: s.fillna("").str.len().mean().round(1)
    ).to_string())
PY
```

**Resultado esperado:** ambas as versões carregam sem erro e o comprimento médio do campo
`Base_Legal` é maior na V3 para *Golpes de Desinformação Digital* — reflexo direto da
expansão da base jurídica (LGPD e Arts. 138–140 CP) descrita na seção *Informações
básicas*. A inspeção manual das duas planilhas evidencia a segunda melhoria: leis que a
V2 descartava por abreviação do GPT-4o são preservadas na V3.

> Recursos: < 500 MB de RAM. Sem chamadas de API, sem custo.

## Solução de problemas

| Problema | Causa provável | Solução |
|---|---|---|
| `openai.AuthenticationError` | Chave ausente ou inválida | Repita o Passo 4 da instalação, em **o mesmo terminal** da execução |
| `openai.RateLimitError` | Sem crédito na conta | Adicione crédito no painel da OpenAI |
| `model_not_found: gpt-4o` | Conta sem acesso ao modelo | Verifique o acesso ao `gpt-4o` no painel da OpenAI |
| `IllegalCharacterError` ao salvar o `.xlsx` | Caracteres de controle na resposta (ocorre na V2) | Comportamento conhecido; corrigido na V3 pela sanitização |
| Execução interrompida no meio | Falha de rede | A V3 retoma automaticamente do `backup_rag_*.xlsx` mais recente; basta reexecutar |
| `FileNotFoundError: BrScamsFacebook.xlsx` | Diretório errado | Execute a partir de dentro da pasta da versão (`cd analisando-resultados-v3`) |

---

# Experimentos

Este repositório sustenta a **Reivindicação #3** do artefato principal.

**Tempo total estimado:** ≈ 30 minutos. **Custo estimado:** ≈ US$ 0,60 (executando V2 e V3
com o padrão `N_POR_GRUPO = 5`). Sem GPU.

## Reivindicações #3 — O pipeline RAG impede a citação de dispositivos legais fora da base de conhecimento curada

**Arquivos de configuração:** as constantes no topo de cada `pipeline_rag.py`, listadas na
seção *Informações básicas*. Nenhuma alteração é necessária para reproduzir o resultado do
artigo (`N_POR_GRUPO = 5`, `MODEL = "gpt-4o"`).

**Comandos:**
```bash
export OPENAI_API_KEY="sk-..."          # PowerShell: $env:OPENAI_API_KEY="sk-..."

cd analisando-resultados-v2
python pipeline_rag.py                   # ≈ 15 min, ≈ US$ 0,30
cd ../analisando-resultados-v3
python pipeline_rag.py                   # ≈ 15 min, ≈ US$ 0,30
```

**Recursos esperados:** CPU apenas, < 1 GB de RAM, ≈ 100 MB de disco, ≈ 60 chamadas de API
no total.

**Resultado esperado.** Cada execução regenera o `dataset_teste_rag.xlsx` da respectiva
versão, com ≈ 30 linhas (5 por categoria) e as colunas `Categoria`, `Motivo`, `Base_Legal`
e `Acoes_Recomendadas`.

A reivindicação é verificada em três pontos:

**(a) Confinamento das citações legais.** Para *toda* linha de saída, cada dispositivo
citado em `Base_Legal` deve constar na lista da respectiva categoria (tabela *Categorias e
base jurídica*). Nenhum dispositivo fora dessa lista deve aparecer, em nenhuma das ~30
linhas — é isso que `validar_leis()` garante, removendo citações não reconhecidas da
resposta do GPT-4o.

**(b) Ausência de citação para conteúdo legítimo.** Todas as linhas de categoria `Seguro`
devem ter `Base_Legal` vazia, demonstrando que o pipeline não cita leis quando não há
indício de crime.

**(c) Ganho da V3 sobre a V2.** Comparando as duas planilhas:

| Melhoria | Como observar |
|---|---|
| Expansão da base jurídica | Linhas de *Golpes de Desinformação Digital* na V3 citam LGPD e/ou Arts. 138–140 CP, ausentes na V2 |
| Tokenização no reconhecimento de leis | Linhas em que a V2 devolveu `Base_Legal` vazia apesar de o `Motivo` descrever uma conduta típica — a lei existia, mas foi descartada por abreviação; na V3 ela é preservada |
| Limiares de evidência no system prompt | Menor incidência de Art. 307 e Art. 158 em textos sem impersonação ou ameaça explícita |

**Verificação sem executar (custo zero).** As saídas de referência das três versões **já
estão versionadas** no repositório. Os pontos (a), (b) e (c) podem ser verificados
abrindo diretamente `analisando-resultados-v2/dataset_teste_rag.xlsx` e
`analisando-resultados-v3/dataset_teste_rag.xlsx`.

**Sobre o determinismo.** Por se tratar de geração por LLM, a **redação** dos campos
`Motivo` e `Acoes_Recomendadas` varia entre execuções, e a versão do `gpt-4o` servida pela
OpenAI pode mudar ao longo do tempo. O que é reprodutível — e é o objeto desta
reivindicação — é a **restrição do conjunto de leis citáveis**: independentemente da
redação gerada, nenhum dispositivo fora da base de conhecimento pode sobreviver à
validação.

---

# LICENSE

Este artefato é distribuído sob a **Licença MIT**. O texto completo está no arquivo
[LICENSE](LICENSE) deste repositório.

```
MIT License

Copyright (c) 2026 Bruna Norões

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions: [...]
```

O dataset **BrScamsFacebook** é disponibilizado para fins de pesquisa acadêmica.

> Este software é um protótipo de pesquisa acadêmica. Os resultados podem conter erros e
> **não substituem orientação jurídica profissional**.
