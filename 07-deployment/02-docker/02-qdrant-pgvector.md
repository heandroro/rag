# Qdrant e pgvector em Docker

> Configuração de bancos vetoriais self-hosted em containers para desenvolvimento e produção.

---

## Qdrant em Docker

### Standalone (desenvolvimento)

```bash
docker run -d \
  --name qdrant \
  -p 6333:6333 \
  -p 6334:6334 \
  -v qdrant_storage:/qdrant/storage \
  qdrant/qdrant:latest
```

### Docker Compose (recomendado)

```yaml
# docker-compose.yml
services:
  qdrant:
    image: qdrant/qdrant:v1.7.4    # fixar versão em produção
    ports:
      - "6333:6333"   # REST
      - "6334:6334"   # gRPC
    volumes:
      - qdrant_data:/qdrant/storage
      - ./qdrant_config.yaml:/qdrant/config/production.yaml:ro
    environment:
      - QDRANT__SERVICE__API_KEY=${QDRANT_API_KEY}   # autenticação
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:6333/healthz"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped

volumes:
  qdrant_data:
```

### qdrant_config.yaml

```yaml
service:
  api_key: ${QDRANT_API_KEY}   # autenticação por API key
  
storage:
  # Evitar disco cheio
  optimizers_config:
    deleted_threshold: 0.2
    vacuum_min_vector_number: 1000
```

### Criando collections via código

```python
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

client = QdrantClient(
    url="http://localhost:6333",
    api_key="sua-api-key"   # se configurado
)

client.create_collection(
    collection_name="base_conhecimento",
    vectors_config=VectorParams(
        size=1536,              # dimensão do embedding
        distance=Distance.COSINE
    )
)
```

---

## pgvector em Docker

pgvector é uma extensão do PostgreSQL. Ideal se já usa Postgres ou quer SQL completo + vetores.

### Docker Compose

```yaml
services:
  postgres:
    image: pgvector/pgvector:pg16   # PostgreSQL 16 com pgvector
    environment:
      POSTGRES_USER: ${POSTGRES_USER:-raguser}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB:-ragdb}
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./init.sql:/docker-entrypoint-initdb.d/init.sql:ro
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-raguser} -d ${POSTGRES_DB:-ragdb}"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped

volumes:
  postgres_data:
```

### init.sql — inicialização do schema

```sql
-- Habilitar extensão pgvector
CREATE EXTENSION IF NOT EXISTS vector;

-- Tabela de chunks vetorizados
CREATE TABLE IF NOT EXISTS document_chunks (
    id          BIGSERIAL PRIMARY KEY,
    content     TEXT NOT NULL,
    embedding   vector(1536),       -- dimensão text-embedding-3-small
    metadata    JSONB DEFAULT '{}',
    source      TEXT,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Índice HNSW para busca rápida
CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw_idx
ON document_chunks
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

-- Índice para filtros por metadados
CREATE INDEX IF NOT EXISTS chunks_metadata_gin_idx
ON document_chunks USING gin (metadata);
```

### Uso com LangChain (PGVector)

```python
from langchain_postgres import PGVector
from langchain_openai import OpenAIEmbeddings
import os

CONNECTION_STRING = (
    f"postgresql+psycopg://{os.getenv('POSTGRES_USER')}:"
    f"{os.getenv('POSTGRES_PASSWORD')}@localhost:5432/"
    f"{os.getenv('POSTGRES_DB')}"
)

embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

vectorstore = PGVector(
    embeddings=embeddings,
    collection_name="base_conhecimento",
    connection=CONNECTION_STRING,
    use_jsonb=True
)

# Adicionar documentos
vectorstore.add_documents(chunks)

# Buscar
docs = vectorstore.similarity_search("minha query", k=5)
```

---

## Qdrant vs. pgvector em Docker — quando usar cada um

| Critério | Qdrant | pgvector |
|---|---|---|
| **Já usa PostgreSQL** | Não essencial | ✅ Prefira pgvector |
| **Só precisa de vetores** | ✅ Mais simples | ⚠️ Overhead do Postgres |
| **Hybrid search nativo** | ✅ Sparse + dense | ⚠️ Requer SQL customizado |
| **Filtragem rica de metadados** | ✅ Excelente | ✅ JSONB é poderoso |
| **Escala de dados** | ✅ Ótimo | ✅ Bom (com tuning) |
| **Backup integrado** | Volume Docker | pg_dump + scripts |
| **Transações ACID** | ❌ Não | ✅ Total |

---

## Backup dos dados vetoriais

### Qdrant (snapshots)

```bash
# Criar snapshot
curl -X POST "http://localhost:6333/collections/base_conhecimento/snapshots"

# Listar snapshots
curl "http://localhost:6333/collections/base_conhecimento/snapshots"

# Restaurar (no Qdrant destino)
curl -X POST "http://localhost:6333/collections/base_conhecimento/snapshots/recover" \
  -H "Content-Type: application/json" \
  -d '{"location": "file:///qdrant/storage/snapshots/..."}'
```

### pgvector (pg_dump)

```bash
# Backup
docker compose exec postgres pg_dump -U raguser -Fc ragdb > backup_$(date +%Y%m%d).dump

# Restore
docker compose exec -T postgres pg_restore -U raguser -d ragdb < backup_20241201.dump
```

---

## Leitura seguinte

- [Ollama em container](./03-ollama-em-container.md)
- [VPS com Gunicorn + Nginx](../03-vps-servidor-proprio/01-gunicorn-nginx.md)
