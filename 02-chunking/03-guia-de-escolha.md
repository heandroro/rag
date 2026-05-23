# Guia de Escolha da Estratégia de Chunking

> Responda às perguntas abaixo para determinar a melhor estratégia e configuração de chunking para o seu caso.

---

## Pergunta 1 — Qual é o tipo de documento?

```
├── Texto não estruturado (emails, artigos, transcrições)
│   └── Recursive Character Splitting — ponto de partida
│       chunk_size: 512, overlap: 50
│
├── Markdown (wikis, documentação, Confluence exportado)
│   └── MarkdownHeaderTextSplitter — divide por cabeçalhos
│
├── HTML (páginas web scrapeadas)
│   └── HTMLHeaderTextSplitter ou BeautifulSoup pré-processado
│
├── PDF com boa estrutura (relatórios com sumário, manuais)
│   └── unstructured + structure-based chunking
│
├── PDF escaneado ou de baixa qualidade (PDFs antigos, certidões)
│   └── OCR (tesseract, AWS Textract) + Recursive splitting
│
├── Código-fonte
│   └── Dividir por função/classe usando AST ou RecursiveCharacterTextSplitter
│       com separadores de código ("\nclass ", "\ndef ", etc.)
│
└── Tabelas ou dados estruturados (Excel, CSV)
    └── Não usar embedding por linha — serializar em texto descritivo
        "Linha 3: Produto=Notebook, Preço=2500, Estoque=12"
```

---

## Pergunta 2 — Qual é a natureza das queries esperadas?

```
├── Perguntas factuais curtas ("Qual é o prazo X?", "Quem é o responsável por Y?")
│   └── Chunks MENORES (256–512 tokens) — precisão
│
├── Perguntas que exigem contexto amplo ("Como funciona o processo de Z?")
│   └── Chunks MAIORES (512–1024 tokens) — contexto
│
├── Perguntas analíticas que cruzam informações de várias partes
│   └── Chunking hierárquico (Parent-Child) + Sub-Question Engine
│       → [05 Sub-Question Engine](../05-tecnicas-avancadas/05-sub-question-engine.md)
│
└── Queries mistas (não sei o que os usuários vão perguntar)
    └── 512 tokens com overlap de 100 — equilíbrio seguro
```

---

## Pergunta 3 — Qual é o orçamento de ingestão?

```
├── Zero custo de API, apenas compute local
│   └── Recursive ou Structure-based — não usa LLM na ingestão
│
├── Custo de embedding aceitável, zero custo de LLM adicional
│   └── Semantic Chunking — usa embedding mas não LLM de linguagem
│
└── Custo de LLM na ingestão aceitável (qualidade máxima é prioritária)
    └── Contextual Chunking (Anthropic-style) — usa LLM por chunk
        Estimativa: ~500 tokens de entrada + 50 de saída por chunk
        Para 10.000 chunks: ~5,5M tokens de input → ~$5 com GPT-4o-mini
```

---

## Pergunta 4 — Os documentos mudam com frequência?

```
├── Documentos estáticos (mudam raramente)
│   └── Qualquer estratégia — reindexar raramente não é problema
│
└── Documentos dinâmicos (atualizações frequentes)
    └── Prefira chunks identificáveis por ID único (hash do conteúdo)
        Para atualizar: deletar chunks do documento antigo, inserir os novos
        Evitar reindexar toda a base por mudança em um documento
```

---

## Tabela de decisão rápida

| Tipo de documento | Queries esperadas | Estratégia recomendada | chunk_size | overlap |
|---|---|---|---|---|
| Texto geral / emails | Factuais curtas | Recursive | 256–512 | 50 |
| Artigos, relatórios | Contextuais | Recursive | 512–1024 | 100 |
| Markdown / wikis | Navegação por tema | MarkdownHeader | Por seção | 0 |
| PDFs estruturados | Mistas | Structure-based | Por seção | 0–50 |
| PDFs densos (técnicos, jurídicos) | Precisão crítica | Contextual Chunking | 512 | 100 |
| Código | Por função/método | AST-based | Por bloco | 0–50 |
| Papers acadêmicos | Analíticas | Semantic | Variável | — |
| Base multilíngue | Mistas | Recursive + bge-m3 | 512 | 100 |

---

## Como validar a escolha

Antes de indexar tudo, faça um teste rápido:

1. **Selecione 20–30 documentos representativos** da sua base
2. **Crie 10–15 perguntas** com respostas conhecidas (seu ground truth)
3. **Indexe com a estratégia escolhida**
4. **Rode as queries e avalie** manualmente: o trecho correto aparece nos top-3?
5. Se não, ajuste chunk_size ou troque de estratégia
6. Só então indexe a base completa

Ferramentas para avaliação sistemática: [02 Como avaliar](../06-avaliacao/02-como-avaliar.md)

---

## Sinais de que o chunking está errado

| Sintoma | Provável causa | Solução |
|---|---|---|
| Respostas corretas mas incompletas | Chunk muito pequeno — informação fragmentada | Aumentar chunk_size ou usar chunk expansion |
| Retrieval traz trechos irrelevantes | Chunk muito grande — embedding genérico | Reduzir chunk_size |
| Respostas corretas mas sem contexto de qual seção/documento | Metadados ausentes nos chunks | Adicionar source, section, page nos metadados |
| Chunks com frases cortadas no meio | Separator inadequado | Usar Recursive com separadores apropriados |
| Qualidade boa no teste, ruim em produção | Overfitting ao conjunto de teste | Diversificar o conjunto de avaliação |

---

## Leitura seguinte

- [01 Conceitos de bancos vetoriais](../03-bancos-vetoriais/01-conceitos.md)
- [06 Avaliação — Como avaliar](../06-avaliacao/02-como-avaliar.md)
