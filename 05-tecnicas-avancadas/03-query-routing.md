# Query Routing

> Roteamento de queries para diferentes índices, retrievers ou ferramentas dependendo do conteúdo da pergunta.

---

## O problema

Quando a base de conhecimento é heterogênea (RH + Financeiro + Técnico + Jurídico), uma busca única em todos os índices:
- Retorna resultados irrelevantes de outras categorias
- Dilui o top-k com chunks do domínio errado
- Aumenta o custo de processamento

**Query routing** classifica a pergunta antes de buscá-la, direcionando para o índice correto.

---

## Tipos de routing

### 1. LLM-based routing (mais flexível)

O LLM classifica a query e decide qual índice usar:

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

router_prompt = ChatPromptTemplate.from_template("""
Classifique a pergunta abaixo em uma das categorias:
- rh: perguntas sobre férias, benefícios, contratos de trabalho, condutas
- juridico: perguntas sobre contratos, obrigações legais, processos
- tecnico: perguntas sobre sistemas, APIs, infraestrutura, código
- geral: não se enquadra em nenhuma das anteriores

Responda apenas com a categoria (uma palavra).

Pergunta: {question}
""")

router_chain = router_prompt | llm | StrOutputParser()

def route_query(question: str) -> str:
    return router_chain.invoke({"question": question}).strip().lower()

# Uso
category = route_query("Quantos dias de férias um funcionário tem direito?")
# → "rh"
```

### 2. Embedding-based routing (mais rápido)

Usa similaridade de embeddings para classificar a query em relação a descrições de cada índice:

```python
from langchain_openai import OpenAIEmbeddings
import numpy as np

embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

# Descrições dos índices disponíveis
index_descriptions = {
    "rh": "políticas de RH, férias, benefícios, condutas, contratos de trabalho",
    "juridico": "contratos, termos legais, obrigações, processos judiciais",
    "tecnico": "documentação técnica, APIs, sistemas, infraestrutura, código"
}

# Pré-computar embeddings das descrições
desc_embeddings = {
    name: embeddings.embed_query(desc)
    for name, desc in index_descriptions.items()
}

def route_by_embedding(question: str) -> str:
    query_emb = np.array(embeddings.embed_query(question))
    scores = {}
    for name, desc_emb in desc_embeddings.items():
        desc_emb_arr = np.array(desc_emb)
        scores[name] = np.dot(query_emb, desc_emb_arr) / (
            np.linalg.norm(query_emb) * np.linalg.norm(desc_emb_arr)
        )
    return max(scores, key=scores.get)
```

### 3. Keyword-based routing (mais simples, mais rápido)

Para casos onde as categorias têm vocabulário distinto e previsível:

```python
def route_by_keywords(question: str) -> str:
    question_lower = question.lower()
    
    rh_keywords = ["férias", "salário", "benefício", "demissão", "contratação", "clt", "pis"]
    juridico_keywords = ["contrato", "cláusula", "rescisão", "juízo", "processo", "prazo"]
    tecnico_keywords = ["api", "endpoint", "docker", "deploy", "banco de dados", "erro", "log"]
    
    scores = {
        "rh": sum(1 for kw in rh_keywords if kw in question_lower),
        "juridico": sum(1 for kw in juridico_keywords if kw in question_lower),
        "tecnico": sum(1 for kw in tecnico_keywords if kw in question_lower)
    }
    
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "geral"
```

---

## Pipeline completo com LangChain

```python
from langchain_core.runnables import RunnableLambda

# Retrievers por domínio
retrievers = {
    "rh": vectorstore_rh.as_retriever(search_kwargs={"k": 5}),
    "juridico": vectorstore_juridico.as_retriever(search_kwargs={"k": 5}),
    "tecnico": vectorstore_tecnico.as_retriever(search_kwargs={"k": 5}),
    "geral": vectorstore_geral.as_retriever(search_kwargs={"k": 5})
}

def route_and_retrieve(inputs):
    question = inputs["question"]
    category = route_query(question)
    retriever = retrievers.get(category, retrievers["geral"])
    docs = retriever.invoke(question)
    return {"context": docs, "question": question, "category": category}

# Chain com roteamento
chain = (
    RunnableLambda(route_and_retrieve)
    | {
        "context": lambda x: "\n\n".join(d.page_content for d in x["context"]),
        "question": lambda x: x["question"]
    }
    | prompt
    | llm
    | StrOutputParser()
)

response = chain.invoke({"question": "Quantos dias de férias tenho direito?"})
```

---

## Multi-index routing com LlamaIndex

```python
from llama_index.core.tools import QueryEngineTool
from llama_index.core.query_engine import RouterQueryEngine
from llama_index.core.selectors import LLMSingleSelector

tools = [
    QueryEngineTool.from_defaults(
        query_engine=index_rh.as_query_engine(),
        description="Use para perguntas sobre férias, benefícios e políticas de RH"
    ),
    QueryEngineTool.from_defaults(
        query_engine=index_juridico.as_query_engine(),
        description="Use para perguntas sobre contratos, cláusulas e obrigações legais"
    ),
    QueryEngineTool.from_defaults(
        query_engine=index_tecnico.as_query_engine(),
        description="Use para perguntas sobre sistemas, APIs e infraestrutura técnica"
    )
]

router_engine = RouterQueryEngine(
    selector=LLMSingleSelector.from_defaults(),  # ou PydanticSingleSelector
    query_engine_tools=tools,
    verbose=True
)

response = router_engine.query("Qual é a API de geração de relatórios?")
# → Automaticamente roteado para index_tecnico
```

---

## Quando usar query routing

- Base de conhecimento com **domínios muito distintos** (diferentes vocabulários, audiences)
- **Performance:** indexar tudo junto degradaria a qualidade — índices menores e especializados são mais precisos
- **Permissões:** diferentes usuários têm acesso a diferentes domínios
- **Custo:** evitar varrer toda a base quando a query é claramente específica

---

## Leitura seguinte

- [04 Multi-Query Retriever](./04-multi-query.md)
- [05 Sub-Question Engine](./05-sub-question-engine.md)
