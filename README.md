<div align="center">

# VeritaPlugin — Pipeline RAG Jurídico para Detecção de Golpes no Facebook

*Documentação da evolução do pipeline de Engenharia de Prompt e RAG utilizado no VeritaPlugin: da anotação do dataset ao sistema de análise jurídica com GPT-4o.*

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![GPT-4o](https://img.shields.io/badge/LLM-GPT--4o-412991?logo=openai&logoColor=white)
![BERTimbau](https://img.shields.io/badge/NLP-BERTimbau-blue)
![RAG](https://img.shields.io/badge/Arquitetura-RAG-orange)
![TCC](https://img.shields.io/badge/TCC-2026-purple)

**[🌐 Acesse o site do VeritaPlugin](https://verita-plugin-web-site.vercel.app/)**

**Autora:** Bruna Norões — Trabalho de Conclusão de Curso (TCC)

</div>

---

> [!WARNING]
> **Chaves de API:** Os arquivos `pipeline_rag.py` das versões V2 e V3 originalmente continham uma chave de API da OpenAI hardcoded. Ela foi substituída por `os.getenv("OPENAI_API_KEY")`. Antes de executar o código, defina a variável de ambiente `OPENAI_API_KEY` com sua própria chave. **Nunca commite chaves de API em repositórios públicos.**

---

## Visão Geral

O Facebook é o principal vetor de golpes digitais no Brasil. Vítimas não apenas perdem dinheiro — elas frequentemente não sabem que sofreram um crime, quais leis os protegem ou quais ações tomar. O **VeritaPlugin** é uma extensão para Chrome que detecta golpes em postagens do Facebook em tempo real, classifica o tipo de fraude e apresenta ao usuário: o motivo da suspeita, as leis brasileiras aplicáveis e as ações recomendadas.

O sistema combina dois componentes principais:

1. **BERTimbau** — modelo de linguagem português fine-tuned para classificar o texto da postagem em uma das 6 categorias de golpe.
2. **Pipeline RAG jurídico** — recupera o contexto legal correspondente à categoria e envia para o GPT-4o gerar uma análise estruturada com base exclusivamente no conhecimento curado.

Este repositório documenta a **evolução em três versões** do pipeline de Prompt Engineering e RAG, constituindo o artefato de pesquisa reproduzível do TCC.

---

## Por que RAG? Por que Engenharia de Prompt?

### O problema da alucinação de leis

Modelos de linguagem (LLMs) são capazes de gerar citações jurídicas plausíveis e completamente fictícias. No contexto de detecção de golpes, uma lei inventada apresentada a uma vítima é **pior do que nenhuma lei**: ela pode orientar o registro de um boletim de ocorrência com dispositivos inexistentes, prejudicando o processo judicial.

O RAG resolve esse problema ao **restringir o espaço de resposta do modelo**: o GPT-4o só pode citar o que está explicitamente no contexto injetado pela `BASE_CONHECIMENTO`. Se a lei não estiver no contexto, ela não deve aparecer no output — e o sistema de validação de leis remove qualquer citação não reconhecida.

### Consistência e rastreabilidade

Sem RAG, o mesmo texto de golpe pode gerar citações diferentes a cada chamada de API. Com RAG, cada categoria mapeia deterministicamente para o mesmo conjunto de leis candidatas. Isso torna os resultados **auditáveis e comparáveis** — essencial tanto para a avaliação acadêmica quanto para um produto real.

### Como a Engenharia de Prompt evoluiu

A qualidade do output de um sistema RAG depende tanto do **conhecimento recuperado** quanto do **prompt que instrui o modelo**. A evolução de V2 para V3 demonstra isso diretamente:

- **V2:** System prompt com 7 regras focadas em formato (use JSON, não invente leis, seja conciso).
- **V3:** System prompt com princípios jurídicos substantivos adicionados:
  - `PREMISSA FUNDAMENTAL — CATEGORIA É VERDADE ABSOLUTA`: impede o modelo de questionar a classificação do BERTimbau e desviar a análise.
  - `PRINCÍPIO CENTRAL — Prefira o falso negativo ao falso positivo`: instrui o modelo a omitir uma lei se não houver evidência clara no texto, em vez de citá-la "por precaução".
  - Limiares de evidência por lei: `"Art. 307 exige impersonação explícita"`, `"Art. 158 exige ameaça explícita"`, `"Arts. 138-140 exigem atribuição de fato falso a pessoa identificável"`.

Esses acréscimos reduziram citações de leis inapropriadas sem comprometer a cobertura jurídica legítima.

---

## Arquitetura do Sistema

```
  Postagem do Facebook
          │
          ▼
  ┌──────────────────┐
  │   BERTimbau      │  ← classificador fine-tuned em português
  │  (Categoria +    │
  │    Score)        │
  └──────────────────┘
          │
          │  categoria + score de confiança
          ▼
  ┌──────────────────────┐
  │  BASE_CONHECIMENTO   │  ← conhecimento jurídico curado por categoria
  │  (base_conhecimento  │    (definição, modus operandi, leis, análise,
  │       .py)           │     ações recomendadas)
  └──────────────────────┘
          │
          │  contexto RAG injetado no prompt
          ▼
  ┌──────────────────────┐
  │  Engenharia de       │
  │  Prompt              │
  │  (montar_prompt)     │
  └──────────────────────┘
          │
          │  prompt estruturado (system + user)
          ▼
  ┌──────────────────────┐
  │      GPT-4o          │  ← Structured Outputs com JSON Schema
  │   (OpenAI API)       │
  └──────────────────────┘
          │
          │  JSON bruto
          ▼
  ┌──────────────────────┐
  │  Validação de Leis   │  ← filtra leis não reconhecidas
  │  (validar_leis)      │    V2: substring simples
  │                      │    V3: tokenização robusta
  └──────────────────────┘
          │
          ▼
  ┌─────────────────────────────────────────────┐
  │  Output: Categoria, Motivo,                 │
  │          Base_Legal, Acoes_Recomendadas      │
  └─────────────────────────────────────────────┘
          │
          ▼
    dataset_teste_rag.xlsx
```

> O VeritaPlugin integra o output deste pipeline para exibir alertas ao usuário em tempo real no navegador.

---

## Estrutura do Repositório

```
evolucao-prompt-RAG/
│
├── analisando-resultados-v1/        # V1: Anotação do dataset de treinamento
│   ├── annotate_dataset.py          # Chama GPT-5 para gerar Motivo, Ação e Legislação
│   ├── dataset_treinamento.xlsx     # Dataset de entrada com mensagens e categorias
│   └── dataset_preenchido.xlsx      # Output anotado (usado para treinar o BERTimbau)
│
├── analisando-resultados-v2/        # V2: Primeira implementação RAG
│   ├── base_conhecimento.py         # BASE_CONHECIMENTO + montar_prompt()
│   ├── pipeline_rag.py              # Pipeline RAG com validação de leis por substring
│   ├── BrScamsFacebook.xlsx         # Dataset de entrada
│   └── dataset_teste_rag.xlsx       # Output com Categoria, Motivo, Base_Legal, Acoes
│
├── analisando-resultados-v3/        # V3: RAG aprimorado (versão de produção)
│   ├── base_conhecimento.py         # Base jurídica expandida + system prompt V3
│   ├── pipeline_rag.py              # Pipeline com sanitização, token-matching e retomada
│   ├── BrScamsFacebook.xlsx         # Dataset de entrada
│   └── dataset_teste_rag.xlsx       # Output aprimorado
│
├── .gitignore
└── README.md
```

---

## Evolução do Pipeline: V1 → V2 → V3

Cada versão representa uma iteração deliberada de pesquisa, endereçando limitações identificadas na versão anterior.

### Tabela Comparativa

| Característica | V1 | V2 | V3 |
|---|---|---|---|
| **Abordagem** | Chamada direta de API | RAG estruturado | RAG aprimorado |
| **Base de conhecimento** | Lista de leis hardcoded por categoria | `BASE_CONHECIMENTO` com definição, modus operandi, leis, análise e ações | Idem V2 + novas leis (LGPD p/ desinformação, Arts. 138–140 CP) |
| **Modelo LLM** | GPT-5 | GPT-4o | GPT-4o |
| **Injeção de contexto** | Não | Sim, via `montar_prompt()` | Sim + system prompt com princípios jurídicos |
| **Validação de leis** | Nenhuma | Substring simples | Tokenização robusta (número de lei, artigo, siglas) |
| **Saída estruturada** | JSON Schema (`response_format`) | JSON Schema (`response_format`) | JSON Schema (`response_format`) |
| **Sanitização de texto** | Não | Não | Sim (remove caracteres de controle para compatibilidade XLSX) |
| **Recuperação de falhas** | Backup a cada 3 linhas | Backup a cada 5 linhas | Retomada automática do backup mais recente |
| **Colunas de output** | Motivo, Ação Recomendada, Legislação | Categoria, Motivo, Base_Legal, Acoes_Recomendadas | Idem V2 (mais robusto) |
| **Categoria "Seguro"** | Não contemplada | Contemplada (sem leis aplicáveis) | Contemplada (sem leis aplicáveis) |

---

### Detalhamento das Melhorias de V2 para V3

#### 1. Expansão da base jurídica

A categoria **Golpes de Desinformação Digital** na V2 contava apenas com o Art. 171 do Código Penal. Dois casos não eram cobertos:

- Bots que coletam dados pessoais para disseminar desinformação → adicionada a **LGPD (Lei nº 13.709/2018)**
- Fake news que difama uma pessoa identificável → adicionados os **Arts. 138–140 CP** (Calúnia, Difamação, Injúria)

Essa foi uma decisão de análise jurídica substantiva, não apenas uma mudança técnica.

#### 2. Reconhecimento de leis por tokenização

A V2 usava correspondência por substring simples:
```python
# V2 — falha quando o GPT reformula o nome da lei
if lei.lower() in texto_gerado.lower():
    ...
```

O GPT-4o frequentemente abrevia os nomes das leis (ex.: escreve `"Art. 171"` em vez de `"Art. 171 do Código Penal (Estelionato)"`), fazendo a validação falhar e remover leis válidas.

A V3 introduziu `_tokens_da_lei()`, que extrai múltiplos identificadores por lei:
```python
# V3 — reconhece "Art. 171", "artigo 171", "14.155/2021", "LGPD", "CDC", etc.
def _tokens_da_lei(nome_lei: str) -> list[str]:
    tokens = [nome_lei.lower()]
    # extrai número de lei, número de artigo, siglas conhecidas...
```

#### 3. System prompt com princípios jurídicos rígidos

| Aspecto | V2 | V3 |
|---|---|---|
| Princípio de categoria | Não especificado | `"PREMISSA FUNDAMENTAL — CATEGORIA É VERDADE ABSOLUTA"` |
| Política de incerteza | `"Não invente leis"` | `"Prefira o falso negativo ao falso positivo"` |
| Limiares por lei | Não especificados | `"Art. 307 exige impersonação explícita"`, `"Art. 158 exige ameaça explícita"`, `"Arts. 138-140 exigem atribuição de fato falso a pessoa identificável"` |

---

## Categorias e Base Jurídica

| Categoria | Leis Cobertas |
|---|---|
| Golpes de Ganho Financeiro Ilusório | Art. 171 CP, Lei 14.155/2021, Art. 307 CP, CDC |
| Golpes de Desinformação Digital | Art. 171 CP, LGPD (Lei 13.709/2018)*, Arts. 138–140 CP* |
| Fraudes em Lojas Virtuais Falsas | Art. 171 CP, Lei 14.155/2021, CDC, LGPD |
| Ataques de Phishing e Roubo de Dados | Art. 171 CP, Lei 14.155/2021, Art. 154-A CP (Lei Carolina Dieckmann), LGPD |
| Golpes Baseados em Relacionamento Romântico | Art. 171 CP, Lei 14.155/2021, Art. 158 CP, Art. 218-C CP, Lei Maria da Penha |
| Seguro | Nenhuma (conteúdo legítimo) |

*\* Adicionadas na V3*

---

## Como Executar

### Pré-requisitos

- Python 3.10+
- Uma chave de API da OpenAI com acesso ao GPT-4o

### Instalação

```bash
pip install openai pandas openpyxl
```

### Configuração da chave de API

**Linux/macOS:**
```bash
export OPENAI_API_KEY="sua-chave-aqui"
```

**Windows (CMD):**
```cmd
set OPENAI_API_KEY=sua-chave-aqui
```

**Windows (PowerShell):**
```powershell
$env:OPENAI_API_KEY="sua-chave-aqui"
```

### Executando cada versão

**V1 — Anotação do dataset:**
```bash
cd analisando-resultados-v1
python annotate_dataset.py
# Output: dataset_preenchido.xlsx
```

**V2 — Pipeline RAG:**
```bash
cd analisando-resultados-v2
python pipeline_rag.py
# Output: dataset_teste_rag.xlsx
```

**V3 — Pipeline RAG aprimorado:**
```bash
cd analisando-resultados-v3
python pipeline_rag.py
# Output: dataset_teste_rag.xlsx
# Retoma automaticamente de backup_rag_*.xlsx se existir
```

### Parâmetros configuráveis (topo de cada `pipeline_rag.py`)

| Constante | Descrição | Padrão |
|---|---|---|
| `N_POR_GRUPO` | Exemplos por combinação (Categoria × Dataset) | `5` |
| `BACKUP_A_CADA` | Frequência de salvamento de backup (em linhas) | `5` |
| `MODEL` | Modelo GPT a utilizar | `"gpt-4o"` |
| `SCORE_SIMULADO` | Score de confiança do BERTimbau simulado | `0.92` |

---

## Contexto Acadêmico

Este repositório é um componente do **Trabalho de Conclusão de Curso (TCC)** de Bruna Norões. O VeritaPlugin é o sistema completo: uma extensão Chrome que integra o classificador BERTimbau com este pipeline RAG jurídico para apresentar análises ao usuário em tempo real.

**Cadeia metodológica do projeto:**

```
GPT-5 anotou o dataset de treinamento (V1)
        ↓
BERTimbau foi treinado nas anotações geradas
        ↓
Pipeline RAG foi desenvolvido e refinado (V2 → V3)
        ↓
VeritaPlugin integra BERTimbau + Pipeline RAG V3
```

O dataset `BrScamsFacebook.xlsx` contém postagens reais do Facebook rotuladas nas 6 categorias de golpe. A V1 do pipeline foi responsável por gerar os campos `Motivo`, `Ação Recomendada` e `Legislação` que compõem os rótulos de treinamento do BERTimbau.

Para mais informações sobre o VeritaPlugin: [verita-plugin-web-site.vercel.app](https://verita-plugin-web-site.vercel.app/)

---

## Tecnologias Utilizadas

| Componente | Tecnologia |
|---|---|
| Linguagem | Python 3.10+ |
| Classificador NLP | BERTimbau (`bert-base-portuguese-cased`) |
| LLM de análise jurídica | GPT-4o (OpenAI) |
| LLM de anotação (V1) | GPT-5 (OpenAI) |
| Saída estruturada | OpenAI Structured Outputs (JSON Schema) |
| Manipulação de dados | pandas, openpyxl |
| Extensão Chrome | VeritaPlugin |

---

## Licença

MIT License — veja o arquivo [LICENSE](LICENSE) para detalhes.

**Autora:** Bruna Norões

> Este software é um projeto de pesquisa acadêmica. Os resultados podem conter erros e **não substituem orientação jurídica profissional**.
