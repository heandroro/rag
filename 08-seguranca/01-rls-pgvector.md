# Row Level Security com pgvector

> Isolamento de dados por usuário ou tenant usando RLS (Row Level Security) do PostgreSQL — padrão Supabase.

---

## O problema do multi-tenant em RAG

Em um sistema RAG com múltiplos usuários ou clientes, cada um deve enxergar apenas seus próprios documentos:

```
Usuário A faz query → deve ver apenas chunks indexados pelo usuário A
Usuário B faz query → deve ver apenas chunks indexados pelo usuário B
```

Sem isolamento, um usuário poderia recuperar documentos de outro — vazamento de dados.

---

## Soluções de isolamento

| Abordagem | Isolamento | Complexidade | Custo |
|---|---|---|---|
| **Índice separado por tenant** | Alto | Alto | Alto |
| **Namespace/collection por tenant** | Alto | Médio | Médio |
| **Filtro por metadados** | Médio | Baixo | Baixo |
| **Row Level Security (RLS)** | Alto | Médio | Baixo |

RLS oferece o melhor custo-benefício quando o vector store é PostgreSQL + pgvector.

---

## Configuração de RLS no PostgreSQL

### Schema com coluna de isolamento

```sql
-- Tabela de chunks com coluna user_id
CREATE TABLE document_chunks (
    id          BIGSERIAL PRIMARY KEY,
    user_id     UUID NOT NULL,          -- isolamento por usuário
    content     TEXT NOT NULL,
    embedding   vector(1536),
    metadata    JSONB DEFAULT '{}',
    source      TEXT,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Índice vetorial
CREATE INDEX ON document_chunks
USING hnsw (embedding vector_cosine_ops);

-- Índice para filtro por user_id
CREATE INDEX ON document_chunks (user_id);
```

### Habilitar e configurar RLS

```sql
-- Habilitar RLS na tabela
ALTER TABLE document_chunks ENABLE ROW LEVEL SECURITY;

-- Política: usuário só vê seus próprios chunks
CREATE POLICY user_isolation ON document_chunks
    FOR ALL
    USING (user_id = current_setting('app.current_user_id')::UUID);

-- Política de serviço (service role pode ver tudo)
CREATE POLICY service_role_all ON document_chunks
    FOR ALL
    TO service_role
    USING (true);
```

---

## Padrão Supabase

No Supabase, o RLS é gerenciado via JWT — o `user_id` vem do token de autenticação:

```sql
-- Política usando auth.uid() do Supabase
CREATE POLICY user_isolation ON document_chunks
    FOR ALL
    USING (user_id = auth.uid());
```

```python
from supabase import create_client
from langchain_community.vectorstores import SupabaseVectorStore
from langchain_openai import OpenAIEmbeddings

# Cliente Supabase autenticado como o usuário
supabase = create_client(
    supabase_url=SUPABASE_URL,
    supabase_key=USER_JWT_TOKEN    # token do usuário — RLS aplicado automaticamente
)

embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

vectorstore = SupabaseVectorStore(
    client=supabase,
    embedding=embeddings,
    table_name="document_chunks",
    query_name="match_documents"    # função RPC de busca vetorial
)

# RLS garante que apenas os chunks do usuário autenticado são retornados
docs = vectorstore.similarity_search("minha query", k=5)
```

---

## Padrão sem Supabase (PostgreSQL puro)

```python
import psycopg
from langchain_postgres import PGVector
from langchain_openai import OpenAIEmbeddings
import uuid

class TenantPGVector:
    """Wrapper que configura o user_id antes de cada operação."""

    def __init__(self, connection_string: str, user_id: uuid.UUID):
        self.connection_string = connection_string
        self.user_id = user_id
        self.embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

    def _get_vectorstore(self):
        # PGVector com connection customizado que seta o user_id
        vectorstore = PGVector(
            embeddings=self.embeddings,
            collection_name="document_chunks",
            connection=self.connection_string,
            use_jsonb=True
        )
        return vectorstore

    def add_documents(self, docs):
        # Adicionar user_id como metadado em todos os docs
        for doc in docs:
            doc.metadata["user_id"] = str(self.user_id)
        self._get_vectorstore().add_documents(docs)

    def search(self, query: str, k: int = 5):
        # Filtrar por user_id via metadados
        return self._get_vectorstore().similarity_search(
            query,
            k=k,
            filter={"user_id": str(self.user_id)}
        )
```

---

## Configurando o `app.current_user_id` na conexão

Para que o RLS funcione com `current_setting`, é necessário setar a variável na sessão:

```python
import psycopg
import uuid

def get_connection_for_user(user_id: uuid.UUID):
    conn = psycopg.connect(DATABASE_URL)
    # Configurar user_id na sessão — RLS usa isso
    conn.execute(
        "SELECT set_config('app.current_user_id', %s, true)",
        [str(user_id)]
    )
    return conn
```

---

## Tenant isolation com Qdrant (namespaces)

Qdrant não tem RLS nativa, mas suporta isolamento por collection ou por payload filter:

```python
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue

client = QdrantClient(url="http://localhost:6333")

def search_for_user(query_vector: list, user_id: str, k: int = 5):
    return client.query_points(
        collection_name="base_conhecimento",
        query=query_vector,
        query_filter=Filter(
            must=[FieldCondition(
                key="user_id",
                match=MatchValue(value=user_id)
            )]
        ),
        limit=k
    )
```

> Diferença importante: com Qdrant, a segurança do filtro depende do código da aplicação. Com pgvector + RLS, o banco de dados impõe o isolamento independente do código — mais seguro.

---

## Leitura seguinte

- [Boas práticas de segurança](./02-boas-praticas.md)
- [pgvector em Docker](../07-deployment/02-docker/02-qdrant-pgvector.md)
