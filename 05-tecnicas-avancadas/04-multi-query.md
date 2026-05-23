# Multi-Query Retriever

> Gera múltiplas variações da query original para aumentar o recall, depois consolida os resultados.

---

## O problema do vocabulário único

A busca vetorial é sensível à formulação da query. Uma pergunta formulada de forma diferente pode recuperar chunks completamente diferentes:

```
Query A: "Como cancelar minha assinatura?"
Query B: "Quero encerrar o plano"
Query C: "Procedimento para rescisão de contrato"

→ Todas significam a mesma coisa, mas podem recuperar chunks distintos
   dependendo de como a base foi escrita
```

**Multi-Query Retriever** resolve isso gerando as 3 variações automaticamente e buscando todas.

---

## Como funciona

```
Query original: "Como cancelar minha assinatura?"
        │
        ▼
  LLM gera 3–5 variações:
  ┌─ "Qual é o processo de cancelamento de conta?"
  ├─ "Como encerrar meu plano ativo?"
  └─ "Procedimentos para rescisão de serviço"
        │
        ▼
  Busca vetorial para cada variação → resultados 1, 2, 3
        │
        ▼
  Deduplicação por conteúdo/hash
        │
        ▼
  Top-k consolidado → LLM
```

---

## Implementação com LangChain

```python
from langchain.retrievers.multi_query import MultiQueryRetriever
from langchain_openai import ChatOpenAI
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

vectorstore = Chroma(
    collection_name="base_conhecimento",
    embedding_function=OpenAIEmbeddings()
)

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

retriever = MultiQueryRetriever.from_llm(
    retriever=vectorstore.as_retriever(search_kwargs={"k": 5}),
    llm=llm,
    include_original=True   # também busca com a query original
)

# Uso — transparente para o chamador
docs = retriever.invoke("Como cancelar minha assinatura?")
# Internamente: gera 3 variações + original, busca todas, deduplica
print(f"Documentos únicos recuperados: {len(docs)}")
```

### Customizando o prompt de geração de queries

```python
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import BaseOutputParser

class LineListOutputParser(BaseOutputParser):
    def parse(self, text: str):
        lines = text.strip().split("\n")
        return [line.strip() for line in lines if line.strip()]

output_parser = LineListOutputParser()

query_prompt = PromptTemplate(
    input_variables=["question"],
    template="""Você é um assistente que gera variações de perguntas para melhorar a busca em documentos.
Gere 4 versões alternativas da pergunta abaixo, usando vocabulário diferente mas mantendo o mesmo significado.
Retorne apenas as perguntas, uma por linha, sem numeração.

Pergunta original: {question}

Versões alternativas:""",
)

retriever = MultiQueryRetriever(
    retriever=vectorstore.as_retriever(search_kwargs={"k": 5}),
    llm_chain=query_prompt | llm | output_parser,
    include_original=True
)
```

---

## Implementação com LlamaIndex

```python
from llama_index.core.indices.query.query_transform.base import (
    StepDecomposeQueryTransform,
    HyDEQueryTransform,
)
# Versão mais simples: usar MultiStepQueryEngine

from llama_index.core.query_engine import MultiStepQueryEngine
from llama_index.core.question_gen import LLMQuestionGenerator
from llama_index.core.indices.query.query_transform import StepDecomposeQueryTransform

step_decompose_transform = StepDecomposeQueryTransform(
    llm=llm,
    verbose=True
)

multi_step_engine = MultiStepQueryEngine(
    query_engine=index.as_query_engine(),
    query_transform=step_decompose_transform,
    index_summary="Documentos sobre políticas e procedimentos da empresa"
)

response = multi_step_engine.query("Como cancelar minha assinatura?")
```

---

## Custos e trade-offs

| Aspecto | Impacto |
|---|---|
| **Custo LLM** | 3–5x mais chamadas de embedding + 1 chamada extra ao LLM para gerar queries |
| **Latência** | +50–200ms pela geração das variações (pode ser paralelizado) |
| **Recall** | +10–25% de documentos relevantes recuperados |
| **Noise** | Pode recuperar mais documentos irrelevantes — combinar com reranking |

**Melhor combinado com reranking:** Multi-Query aumenta o recall, Reranking aumenta a precisão.

---

## Quando usar

| Cenário | Recomendação |
|---|---|
| Queries de usuários finais (linguagem natural, variada) | ✅ Ideal |
| Queries estruturadas internas (queries programáticas) | ❌ Desnecessário |
| Base com terminologia muito técnica/especializada | ✅ Útil — gera variações técnicas |
| Orçamento de LLM muito limitado | ⚠️ Avaliar custo/benefício |

---

## Leitura seguinte

- [05 Sub-Question Engine](./05-sub-question-engine.md)
- [06 HyDE](./06-hyde.md)
