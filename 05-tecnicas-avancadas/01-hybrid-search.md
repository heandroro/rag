# Hybrid Search — Busca Híbrida

> Combina busca semântica (vetorial/dense) com busca lexical (BM25/sparse) para resultados mais precisos em bases com terminologia específica.

---

## O problema da busca vetorial pura

A busca vetorial captura similaridade semântica, mas falha em casos onde o usuário usa termos exatos que o modelo de embedding pode não capturar bem:

```
Base de documentos contém: "O SKU XJ-4421 tem desconto de 15% até 30/06"

Query do usuário: "XJ-4421"

Busca vetorial: falha — "XJ-4421" não tem representação semântica forte
Busca BM25/lexical: encontra exatamente — match de keyword
```

**Casos onde busca vetorial pura falha:**
- Nomes próprios, siglas (CRM, ERP, CNPJ, SKU)
- Identificadores técnicos (números de versão, códigos de produto, IDs)
- Termos muito específicos do domínio com baixa frequência no corpus de treino
- Nomes de pessoas, empresas, cidades

---

## Como funciona a busca híbrida

```
Query: "prazo recurso XJ-4421"
        │
        ├── Dense encoder → vetor da query → busca por similaridade → top-k vetorial
        │
        └── Sparse encoder (BM25/SPLADE) → vetor esparso → busca por keywords → top-k lexical
                │                              │
                └──────────── Fusion ──────────┘
                                 │
                              Reranking (Reciprocal Rank Fusion ou RRF)
                                 │
                              Top-k final → LLM
```

**Reciprocal Rank Fusion (RRF):** algoritmo que combina as duas listas de resultados ponderando a posição de cada item:

$$\text{RRF}(d) = \sum_{r \in R} \frac{1}{k + r(d)}$$

onde $r(d)$ é a posição do documento $d$ no ranking $r$ e $k$ é uma constante (geralmente 60).

---

## Implementação com LangChain (EnsembleRetriever)

```python
from langchain.retrievers import EnsembleRetriever, BM25Retriever
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

# Documentos já carregados e chunkados
chunks = [...]  # lista de Document objects

# Retriever vetorial
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
vectorstore = Chroma.from_documents(chunks, embeddings)
vector_retriever = vectorstore.as_retriever(search_kwargs={"k": 5})

# Retriever BM25 (lexical)
bm25_retriever = BM25Retriever.from_documents(chunks)
bm25_retriever.k = 5

# Hybrid: alpha controla o peso (0 = só BM25, 1 = só vetorial)
hybrid_retriever = EnsembleRetriever(
    retrievers=[bm25_retriever, vector_retriever],
    weights=[0.4, 0.6]   # 40% BM25, 60% vetorial
)

docs = hybrid_retriever.invoke("XJ-4421 prazo recurso")
```

---

## Implementação com Qdrant (sparse + dense nativo)

O Qdrant suporta sparse vectors nativamente, permitindo busca híbrida sem bibliotecas externas:

```python
from qdrant_client import QdrantClient
from qdrant_client.models import (
    VectorParams, SparseVectorParams, Distance,
    NamedVector, NamedSparseVector, SparseVector
)

client = QdrantClient(url="http://localhost:6333")

# Coleção com vetores dense e sparse
client.create_collection(
    collection_name="hybrid_rag",
    vectors_config={
        "dense": VectorParams(size=1536, distance=Distance.COSINE)
    },
    sparse_vectors_config={
        "sparse": SparseVectorParams()
    }
)

# Inserir com ambos os vetores
client.upsert(
    collection_name="hybrid_rag",
    points=[{
        "id": 1,
        "vector": {
            "dense": dense_embedding,          # vetor denso (OpenAI/bge-m3)
            "sparse": SparseVector(             # vetor esparso (SPLADE/BM25)
                indices=[102, 450, 7823],
                values=[0.5, 0.3, 0.8]
            )
        },
        "payload": {"text": chunk_text, "source": "doc.pdf"}
    }]
)

# Busca híbrida
from qdrant_client.models import Query, FusionQuery, Fusion

results = client.query_points(
    collection_name="hybrid_rag",
    prefetch=[
        Query(nearest=NamedVector(name="dense", vector=dense_query)),
        Query(nearest=NamedSparseVector(name="sparse", vector=sparse_query))
    ],
    query=FusionQuery(fusion=Fusion.RRF),
    limit=5
)
```

---

## Quando usar qual peso (alpha)

| Tipo de query | Recomendação |
|---|---|
| Queries gerais, linguagem natural | 70–80% vetorial, 20–30% BM25 |
| Queries técnicas com termos específicos | 50% vetorial, 50% BM25 |
| Busca por código, IDs, nomes exatos | 20% vetorial, 80% BM25 |
| Base multilíngue | 60–70% vetorial (embeddings multilíngues são fortes) |

**Dica:** se não sabe o tipo de query esperado, comece com 50/50 e avalie com RAGAS.

---

## Implementação com pgvector + full-text search

```sql
-- Busca vetorial + full-text em PostgreSQL
SELECT
    content,
    source,
    (1 - (embedding <=> $1::vector)) AS semantic_score,
    ts_rank(to_tsvector('portuguese', content), plainto_tsquery('portuguese', $2)) AS keyword_score,
    -- RRF simplificado
    (1.0 / (60 + rank() OVER (ORDER BY embedding <=> $1::vector))) +
    (1.0 / (60 + rank() OVER (ORDER BY ts_rank(to_tsvector('portuguese', content),
                                               plainto_tsquery('portuguese', $2)) DESC))) AS rrf_score
FROM document_chunks
WHERE to_tsvector('portuguese', content) @@ plainto_tsquery('portuguese', $2)
   OR (embedding <=> $1::vector) < 0.5
ORDER BY rrf_score DESC
LIMIT 5;
```

---

## Leitura seguinte

- [02 Reranking](./02-reranking.md)
- [03 Query Routing](./03-query-routing.md)
