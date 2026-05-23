# Comparativo de Bancos Vetoriais

> Tabela comparativa detalhada entre os principais bancos vetoriais usados em RAG.

---

## Tabela comparativa principal

| Critério | Pinecone | pgvector | Chroma | FAISS | Qdrant | Weaviate |
|---|---|---|---|---|---|---|
| **Tipo** | Managed SaaS | Extensão PostgreSQL | Biblioteca Python | Biblioteca Python | Self-hosted / Cloud | Self-hosted / Cloud |
| **Hospedagem** | Nuvem apenas | Onde roda Postgres | Local ou servidor | Local | Docker / Qdrant Cloud | Docker / WCS |
| **Dados privados** | ⚠️ Dados na nuvem | ✅ Auto-hospedado | ✅ Local | ✅ Local | ✅ Auto-hospedado | ✅ Auto-hospedado |
| **Índice padrão** | Proprietário | HNSW (IVFFlat também) | HNSW | Flat, IVF, HNSW | HNSW | HNSW |
| **Filtros de metadados** | ✅ Bom | ✅ SQL nativo | ✅ Básico | ❌ Não tem | ✅ Excelente | ✅ Bom |
| **Persistência** | ✅ Gerenciada | ✅ Postgres | ✅ Disco local | ❌ In-memory (padrão) | ✅ Disco | ✅ Disco |
| **Escala horizontal** | ✅ Automática | ⚠️ Manual (Citus/read replicas) | ❌ Single-node | ❌ Single process | ✅ Clustering | ✅ Clustering |
| **Busca híbrida** | ✅ (BM25 nativo) | ⚠️ Via pg_trgm + pgvector | ⚠️ Parcial | ❌ Não | ✅ (sparse + dense) | ✅ BM25 nativo |
| **Multimodalidade** | ⚠️ Apenas vetores | ⚠️ Apenas vetores | ⚠️ Apenas vetores | ⚠️ Apenas vetores | ✅ Payload flexível | ✅ Nativo |
| **API REST** | ✅ | ✅ (PostgREST) | ✅ | ❌ | ✅ | ✅ |
| **SDK Python** | ✅ | ✅ (psycopg2 / sqlalchemy) | ✅ | ✅ | ✅ | ✅ |
| **Custo zero local** | ❌ | ✅ (se já tem Postgres) | ✅ | ✅ | ✅ | ✅ |
| **Setup (tempo)** | Minutos (cloud) | 15 min (Docker) | 5 min | 5 min (código) | 10 min (Docker) | 15 min (Docker) |
| **Produção sem ops** | ✅ | ⚠️ Requer DBA | ❌ | ❌ | ✅ (cloud) | ✅ (cloud) |

---

## Detalhamento por banco

### Pinecone

**Modelo:** Vector Database as a Service. Você não gerencia infraestrutura.

**Planos (2025):**
- **Starter (free):** 1 índice, 100k vetores, 1M queries/mês
- **Standard:** pay-per-use (~$0.096/hora por pod)
- **Serverless:** paga por query e storage

**Pontos fortes:**
- Zero ops — sem Docker, sem VMs, sem patches
- Escala automaticamente
- Hybrid search nativo (sparse + dense)
- SLA garantido

**Pontos fracos:**
- Dados na nuvem da Pinecone (LGPD: requer DPA com a empresa)
- Vendor lock-in
- Custo pode crescer rapidamente em alto volume

**Snippet de uso:**
```python
from pinecone import Pinecone, ServerlessSpec

pc = Pinecone(api_key="PINECONE_API_KEY")

pc.create_index(
    name="meu-rag",
    dimension=1536,
    metric="cosine",
    spec=ServerlessSpec(cloud="aws", region="us-east-1")
)

index = pc.Index("meu-rag")

# Upsert
index.upsert(vectors=[
    {"id": "chunk_1", "values": [0.1, 0.2, ...], "metadata": {"text": "...", "source": "doc.pdf"}}
])

# Query
results = index.query(vector=query_emb, top_k=5, include_metadata=True)
```

---

### pgvector (PostgreSQL)

**Modelo:** extensão do PostgreSQL que adiciona tipo `vector` e operadores de similaridade.

**Por que usar:**
- Você já tem PostgreSQL em produção — reutiliza infra existente
- Dados no seu Postgres = controle total
- SQL completo: JOINs, transações, RLS, triggers

**Configuração:**
```sql
-- Habilitar extensão
CREATE EXTENSION vector;

-- Criar tabela
CREATE TABLE document_chunks (
    id BIGSERIAL PRIMARY KEY,
    content TEXT NOT NULL,
    embedding VECTOR(1536),
    source TEXT,
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Criar índice HNSW
CREATE INDEX ON document_chunks
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

-- Busca
SELECT content, source,
       1 - (embedding <=> '[0.1, 0.2, ...]'::vector) AS similarity
FROM document_chunks
WHERE metadata->>'department' = 'rh'
ORDER BY embedding <=> '[0.1, 0.2, ...]'::vector
LIMIT 5;
```

**Operadores:**
- `<=>` — distância cosine
- `<->` — distância L2 (euclidiana)
- `<#>` — produto interno negativo (inner product)

**Pontos fracos:**
- Performance de busca vetorial inferior a Qdrant/Pinecone em escala muito alta
- Escala horizontal requer Citus ou read replicas

---

### ChromaDB

**Modelo:** banco vetorial open-source em Python. Pode rodar in-memory, em disco local ou como servidor.

**Modos de uso:**
```python
import chromadb

# In-memory (testes)
client = chromadb.Client()

# Persistente em disco
client = chromadb.PersistentClient(path="./chroma_db")

# Servidor HTTP (Docker)
client = chromadb.HttpClient(host="localhost", port=8000)

collection = client.create_collection("documentos")

collection.add(
    documents=["texto do chunk 1", "texto do chunk 2"],
    embeddings=[[0.1, 0.2, ...], [0.3, 0.4, ...]],
    metadatas=[{"source": "doc1.pdf"}, {"source": "doc2.pdf"}],
    ids=["chunk_1", "chunk_2"]
)

results = collection.query(
    query_embeddings=[query_emb],
    n_results=5,
    where={"source": "doc1.pdf"}
)
```

**Pontos fortes:** extremamente fácil de começar, integração direta com LangChain e LlamaIndex  
**Pontos fracos:** não escala para milhões de vetores, sem clustering nativo

---

### FAISS (Facebook AI Similarity Search)

**Modelo:** biblioteca C++/Python da Meta para busca de similaridade. Não é um banco de dados — é uma estrutura de dados em memória.

**Quando usar:** pesquisa, experimentos, quando não precisa de persistência nativa

```python
import faiss
import numpy as np

dimension = 1536
index = faiss.IndexHNSWFlat(dimension, 32)  # M=32

# Adicionar vetores
vectors = np.array([[0.1, 0.2, ...], ...], dtype=np.float32)
index.add(vectors)

# Buscar
query = np.array([[...]], dtype=np.float32)
distances, indices = index.search(query, k=5)

# Persistência manual
faiss.write_index(index, "index.faiss")
index = faiss.read_index("index.faiss")
```

**Pontos fortes:** máxima performance, GPU support, zero overhead de servidor  
**Pontos fracos:** sem metadados nativos (precisa de dict externo), sem API REST, sem filtros

---

### Qdrant

**Modelo:** banco vetorial open-source escrito em Rust. Pode ser Docker local ou Qdrant Cloud.

**Diferencial:** filtros de payload muito flexíveis, suporte a sparse vectors, performance excelente

```python
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

client = QdrantClient(url="http://localhost:6333")

client.create_collection(
    collection_name="documentos",
    vectors_config=VectorParams(size=1536, distance=Distance.COSINE)
)

client.upsert(
    collection_name="documentos",
    points=[
        PointStruct(
            id=1,
            vector=[0.1, 0.2, ...],
            payload={"text": "...", "source": "doc.pdf", "department": "rh"}
        )
    ]
)

results = client.search(
    collection_name="documentos",
    query_vector=query_emb,
    query_filter={"must": [{"key": "department", "match": {"value": "rh"}}]},
    limit=5
)
```

**Pontos fortes:** melhor equilíbrio performance/flexibilidade/ops para self-hosted  
**Pontos fracos:** mais verboso que Chroma na configuração inicial

---

### Weaviate

**Modelo:** banco vetorial open-source com suporte nativo a GraphQL, BM25 e multimodalidade.

**Diferencial:** busca híbrida nativa (fusion de BM25 + vetorial), suporte a múltiplos tipos de mídia

**Pontos fortes:** ótimo para casos com texto + imagem, hybrid search de qualidade  
**Pontos fracos:** curva de aprendizado maior, configuração de schema mais complexa

---

## Leitura seguinte

- [03 Quando usar cada um](./03-quando-usar-cada-um.md)
- [01-local / Chroma e FAISS](../07-deployment/01-local/03-chroma-faiss-local.md)
- [02-docker / Qdrant e pgvector](../07-deployment/02-docker/02-qdrant-pgvector.md)
