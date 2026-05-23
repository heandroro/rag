# Sub-Question Engine

> Decompõe perguntas complexas em sub-perguntas simples, responde cada uma separadamente e sintetiza a resposta final.

---

## O problema das perguntas compostas

Queries complexas frequentemente contêm múltiplas perguntas implícitas que requerem fontes diferentes:

```
Query: "Compare o plano de férias da empresa com as regras da CLT e indique
        se estamos em conformidade. Qual é o impacto financeiro se não estivermos?"

Sub-perguntas implícitas:
  1. Qual é o plano de férias da empresa? (→ docs de RH)
  2. Quais são as regras de férias na CLT? (→ docs jurídicos)
  3. Existe conformidade entre os dois? (→ raciocínio sobre 1 e 2)
  4. Qual é o impacto financeiro de não-conformidade? (→ docs financeiros)
```

Um retriever único não consegue responder isso bem — os chunks de contexto seriam muito heterogêneos.

---

## Como funciona o Sub-Question Engine

```
Query complexa
      │
      ▼
  LLM analisa e gera sub-perguntas
  ┌─ Sub-pergunta 1 → Query Engine A (índice RH)
  ├─ Sub-pergunta 2 → Query Engine B (índice Jurídico)
  └─ Sub-pergunta 3 → Query Engine C (índice Financeiro)
      │                   │                    │
      ▼                   ▼                    ▼
  Resposta 1          Resposta 2           Resposta 3
      │
      └────────── Síntese final pelo LLM ──────────→ Resposta
```

---

## Implementação com LlamaIndex

```python
from llama_index.core.tools import QueryEngineTool, ToolMetadata
from llama_index.core.query_engine import SubQuestionQueryEngine
from llama_index.core import VectorStoreIndex

# Cada índice com sua descrição precisa — a descrição é usada pelo LLM para decidir
# qual query engine acionar para cada sub-pergunta
index_rh = VectorStoreIndex.from_documents(docs_rh)
index_juridico = VectorStoreIndex.from_documents(docs_juridico)
index_financeiro = VectorStoreIndex.from_documents(docs_financeiro)

tools = [
    QueryEngineTool(
        query_engine=index_rh.as_query_engine(),
        metadata=ToolMetadata(
            name="politicas_rh",
            description="Políticas internas de RH: férias, benefícios, horários, condutas"
        )
    ),
    QueryEngineTool(
        query_engine=index_juridico.as_query_engine(),
        metadata=ToolMetadata(
            name="legislacao",
            description="CLT, legislação trabalhista, obrigações legais do empregador"
        )
    ),
    QueryEngineTool(
        query_engine=index_financeiro.as_query_engine(),
        metadata=ToolMetadata(
            name="impacto_financeiro",
            description="Custos, multas, provisões financeiras e impacto monetário"
        )
    )
]

query_engine = SubQuestionQueryEngine.from_defaults(
    query_engine_tools=tools,
    verbose=True  # mostra as sub-perguntas geradas
)

response = query_engine.query(
    "Compare o plano de férias da empresa com as regras da CLT. "
    "Estamos em conformidade? Qual é o impacto financeiro se não estivermos?"
)
```

**Output de debug (verbose=True):**
```
Generated 3 sub questions.
[politicas_rh] Q: Qual é a política de férias da empresa?
[legislacao] Q: Quais são as regras de férias previstas na CLT?
[impacto_financeiro] Q: Qual é o custo ou multa por não conformidade em férias?
[politicas_rh] A: A empresa concede 30 dias corridos...
[legislacao] A: A CLT garante 30 dias corridos após 12 meses...
[impacto_financeiro] A: Multas podem chegar a 1/30 do salário por dia...
```

---

## Quando o Sub-Question Engine é mais eficaz

| Tipo de pergunta | Sub-Question Engine? |
|---|---|
| Perguntas simples e diretas | ❌ Overhead desnecessário |
| Perguntas compostas com múltiplos aspectos | ✅ Ideal |
| Perguntas comparativas entre dois tópicos | ✅ Ideal |
| Análises que requerem múltiplas fontes | ✅ Ideal |
| Perguntas de sumarização de um único documento | ❌ Usar Summary Index |

---

## Otimizando a geração de sub-perguntas

O LLM usa as descrições das ferramentas para decidir o roteamento. **Descrições ruins = sub-perguntas erradas.**

```python
# ❌ Descrição vaga
ToolMetadata(name="docs", description="Documentos da empresa")

# ✅ Descrição específica e acionável
ToolMetadata(
    name="politicas_rh",
    description=(
        "Use esta ferramenta para perguntas sobre: "
        "quantidade de dias de férias, regras de recesso, adicionais de férias, "
        "como solicitar férias, política de férias coletivas, abono pecuniário"
    )
)
```

---

## Sub-Question Engine vs. Query Routing

| Aspecto | Sub-Question Engine | Query Routing |
|---|---|---|
| **Pergunta** | Complexa, multi-aspecto | Simples, mono-aspecto |
| **Índices consultados** | Múltiplos em paralelo | Um único |
| **Custo** | Mais alto (múltiplas queries) | Baixo |
| **Síntese** | Resposta integrada | Resposta direta |

Use **Query Routing** quando a query é direcionada a um domínio específico.  
Use **Sub-Question** quando a query precisa de múltiplos domínios ao mesmo tempo.

---

## Leitura seguinte

- [06 HyDE](./06-hyde.md)
- [07 Agentic RAG](./07-agentic-rag.md)
