# Caso de Uso: Busca Semântica

> Busca por similaridade sem geração de texto — quando você precisa encontrar documentos relevantes, não de uma resposta gerada.

---

## Diferença entre RAG e busca semântica pura

| | Busca semântica pura | RAG completo |
|---|---|---|
| **Saída** | Lista de documentos/trechos | Resposta gerada pelo LLM |
| **LLM** | Não necessário | Obrigatório |
| **Latência** | Muito baixa | Média-alta |
| **Custo por query** | Apenas embedding | Embedding + geração |
| **Controlabilidade** | Alta (você mostra a fonte) | Menor (LLM pode gerar erros) |
| **Casos ideais** | Busca interna, e-commerce, FAQ | Pergunta-resposta, resumos |

Use busca semântica pura quando o usuário precisa **encontrar documentos**, não quando precisa de uma **resposta sintetizada**.

---

## Pipeline básico

```python
# search.py
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma

embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

vectorstore = Chroma(
    persist_directory="storage/chroma",
    embedding_function=embeddings,
    collection_name="artigos"
)

def search(query: str, k: int = 5):
    """Retorna os k documentos mais similares à query."""
    results = vectorstore.similarity_search_with_score(query, k=k)
    return [
        {
            "content": doc.page_content,
            "score": float(score),
            "source": doc.metadata.get("source", ""),
            "page": doc.metadata.get("page", 0)
        }
        for doc, score in results
    ]
```

---

## Busca com filtros de metadados

```python
# Filtrar por categoria e buscar
results = vectorstore.similarity_search(
    "impacto ambiental da produção de baterias",
    k=5,
    filter={"category": "energia-renovavel"}
)

# Com Qdrant — filtros mais poderosos
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue, Range

client = QdrantClient(url="http://localhost:6333")

results = client.query_points(
    collection_name="artigos",
    query=embedding_vector,
    query_filter=Filter(
        must=[
            FieldCondition(key="category", match=MatchValue(value="energia-renovavel")),
            FieldCondition(key="year", range=Range(gte=2020))
        ]
    ),
    limit=5
)
```

---

## Busca com score threshold

```python
def search_with_threshold(query: str, threshold: float = 0.75, k: int = 10):
    """Retorna apenas resultados acima de um score mínimo de relevância."""
    results = vectorstore.similarity_search_with_relevance_scores(query, k=k)
    filtered = [
        {"content": doc.page_content, "score": score, "metadata": doc.metadata}
        for doc, score in results
        if score >= threshold
    ]
    return filtered

# Scores de relevância: 1.0 = idêntico, 0.0 = sem relação
# Threshold de 0.7–0.8 é razoável para maioria dos casos
```

---

## Busca híbrida (dense + sparse)

```python
from langchain.retrievers import EnsembleRetriever
from langchain_community.retrievers import BM25Retriever
from langchain_chroma import Chroma

# Retriever denso (vetorial)
vectorstore = Chroma(persist_directory="storage/chroma", embedding_function=embeddings)
dense_retriever = vectorstore.as_retriever(search_kwargs={"k": 10})

# Retriever esparso (BM25 — requer os documentos em memória)
bm25_retriever = BM25Retriever.from_documents(all_docs, k=10)

# Combinar com Reciprocal Rank Fusion
hybrid_retriever = EnsembleRetriever(
    retrievers=[dense_retriever, bm25_retriever],
    weights=[0.6, 0.4]
)

results = hybrid_retriever.invoke("query do usuário")
```

---

## API de busca semântica

```python
# api.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, field_validator
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from typing import Optional

app = FastAPI(title="Busca Semântica API")

embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
vectorstore = Chroma(persist_directory="storage/chroma", embedding_function=embeddings)

class SearchRequest(BaseModel):
    query: str
    k: int = 5
    threshold: float = 0.0
    category: Optional[str] = None

    @field_validator("query")
    @classmethod
    def validate_query(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("Query não pode ser vazia")
        if len(v) > 500:
            raise ValueError("Query muito longa")
        return v

    @field_validator("k")
    @classmethod
    def validate_k(cls, v):
        if not 1 <= v <= 20:
            raise ValueError("k deve estar entre 1 e 20")
        return v

@app.post("/search")
def search(request: SearchRequest):
    filter_dict = {}
    if request.category:
        filter_dict["category"] = request.category

    results = vectorstore.similarity_search_with_relevance_scores(
        request.query,
        k=request.k,
        filter=filter_dict if filter_dict else None
    )

    hits = [
        {
            "content": doc.page_content,
            "score": round(float(score), 4),
            "source": doc.metadata.get("source", ""),
            "metadata": doc.metadata
        }
        for doc, score in results
        if score >= request.threshold
    ]

    return {"query": request.query, "hits": hits, "total": len(hits)}
```

---

## Exemplo de resposta

```json
{
  "query": "politica de privacidade de dados",
  "hits": [
    {
      "content": "Nossa política de privacidade segue as diretrizes da LGPD...",
      "score": 0.8921,
      "source": "docs/politica-privacidade.pdf",
      "metadata": {"page": 3, "category": "legal"}
    },
    {
      "content": "Os dados coletados são utilizados exclusivamente para...",
      "score": 0.8234,
      "source": "docs/termos-de-uso.pdf",
      "metadata": {"page": 1, "category": "legal"}
    }
  ],
  "total": 2
}
```

---

## Leitura seguinte

- [Agente RAG](./03-agente-rag.md)
- [Técnicas de retrieval](../05-tecnicas-avancadas/01-hybrid-search.md)
