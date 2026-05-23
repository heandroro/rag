# RAG no Google Cloud Platform (GCP)

> Deploy de sistemas RAG usando serviços gerenciados do GCP: Cloud Run, Vertex AI, AlloyDB, e Cloud SQL com pgvector.

---

## Opções de arquitetura no GCP

| Componente | Opção simples | Opção gerenciada | Serverless |
|---|---|---|---|
| **Computação** | GCE (VM) | GKE | Cloud Run |
| **Vector Store** | Qdrant em GCE | Vertex AI Vector Search | Pinecone (externo) |
| **PostgreSQL + pgvector** | GCE | Cloud SQL PostgreSQL | AlloyDB |
| **LLM** | OpenAI API | Vertex AI (Gemini) | Vertex AI |
| **Embeddings** | OpenAI API | Vertex AI Embeddings | Vertex AI |
| **Segredos** | .env | Secret Manager | Secret Manager |

---

## Cloud Run — containers serverless (recomendado para MVP)

Cloud Run é o ponto de entrada mais fácil para RAG no GCP — deploy de container Docker sem gerenciar servidores.

```bash
# Autenticar e configurar projeto
gcloud auth login
gcloud config set project SEU_PROJECT_ID

# Build e push da imagem
gcloud builds submit --tag gcr.io/SEU_PROJECT_ID/rag-api:latest ./api

# Deploy no Cloud Run
gcloud run deploy rag-api \
  --image gcr.io/SEU_PROJECT_ID/rag-api:latest \
  --region us-central1 \
  --platform managed \
  --allow-unauthenticated \        # ou --no-allow-unauthenticated para API privada
  --memory 1Gi \
  --cpu 1 \
  --min-instances 0 \              # scale to zero (economiza custo)
  --max-instances 10 \
  --timeout 120 \                  # timeout para requests com LLM
  --set-secrets "OPENAI_API_KEY=openai-key:latest"  # Secret Manager
```

---

## Vertex AI — LLMs e Embeddings nativos do GCP

```python
from langchain_google_vertexai import ChatVertexAI, VertexAIEmbeddings

# Autenticação via Application Default Credentials
# Em GCE/Cloud Run: automático via service account
# Local: gcloud auth application-default login

llm = ChatVertexAI(
    model_name="gemini-1.5-flash",    # rápido e barato
    # model_name="gemini-1.5-pro",    # mais capaz
    temperature=0,
    max_tokens=2048,
    project="SEU_PROJECT_ID",
    location="us-central1"
)

embeddings = VertexAIEmbeddings(
    model_name="text-multilingual-embedding-002",   # multilíngue, inclui PT-BR
    project="SEU_PROJECT_ID"
)

# Uso normal — mesmo protocolo LangChain
response = llm.invoke("Qual é a capital do Brasil?")
vector = embeddings.embed_query("texto para vetorizar")
```

---

## Cloud SQL PostgreSQL com pgvector

```bash
# Criar instância Cloud SQL
gcloud sql instances create rag-postgres \
  --database-version POSTGRES_16 \
  --tier db-g1-small \
  --region us-central1 \
  --no-backup \                    # habilitar em produção
  --database-flags cloudsql.enable_pgvector=on

# Criar database
gcloud sql databases create ragdb --instance rag-postgres

# Criar usuário
gcloud sql users create raguser \
  --instance rag-postgres \
  --password "${DB_PASSWORD}"
```

```sql
-- Conectar e habilitar extensão
CREATE EXTENSION IF NOT EXISTS vector;
```

```python
# Conexão via Cloud SQL Proxy (recomendado) ou IP privado
import os

# Com Cloud SQL Proxy local (desenvolvimento)
connection = "postgresql+psycopg://raguser:senha@localhost:5432/ragdb"

# Em Cloud Run com Cloud SQL (via unix socket)
DB_CONNECTION_NAME = "project:region:instance-name"
connection = f"postgresql+psycopg://raguser:senha@/{db_name}?host=/cloudsql/{DB_CONNECTION_NAME}"
```

---

## GCS Secret Manager — gerenciar segredos

```python
from google.cloud import secretmanager

def get_secret(secret_id: str, project_id: str) -> str:
    client = secretmanager.SecretManagerServiceClient()
    name = f"projects/{project_id}/secrets/{secret_id}/versions/latest"
    response = client.access_secret_version(request={"name": name})
    return response.payload.data.decode("UTF-8")

# Uso
OPENAI_API_KEY = get_secret("openai-api-key", "SEU_PROJECT_ID")
```

**Criar segredo via CLI:**
```bash
echo -n "sk-..." | gcloud secrets create openai-api-key --data-file=-
```

---

## AlloyDB — PostgreSQL otimizado para vetores

AlloyDB é a versão gerenciada e otimizada do PostgreSQL do GCP, com suporte nativo a pgvector e performance superior:

```bash
# Criar cluster AlloyDB (via Console ou Terraform)
# AlloyDB tem busca vetorial acelerada por hardware
# Preço maior que Cloud SQL, mas performance 10x superior para vetores
```

---

## Vertex AI Vector Search — busca vetorial gerenciada

Para bases muito grandes (> 10M vetores), Vertex AI Vector Search é altamente escalável:

```python
from langchain_google_vertexai import VectorSearchVectorStore
from langchain_google_vertexai import VertexAIEmbeddings

embeddings = VertexAIEmbeddings(model_name="text-multilingual-embedding-002")

vectorstore = VectorSearchVectorStore.from_components(
    project_id="SEU_PROJECT_ID",
    region="us-central1",
    gcs_bucket_name="meu-bucket-rag",
    index_id="1234567890",           # ID do index criado no Console
    endpoint_id="0987654321",        # ID do endpoint implantado
    embedding=embeddings
)

# Buscar
docs = vectorstore.similarity_search("minha query", k=5)
```

---

## Custos estimados (us-central1)

| Componente | Configuração | Custo/mês |
|---|---|---|
| Cloud Run | 1M requests × 1 vCPU × 1s | ~$2–20 |
| Cloud SQL (db-g1-small) | 730h | ~$25 |
| Vertex AI Gemini Flash | 1M tokens input | ~$0.075 |
| Vertex AI Embeddings | 1M tokens | ~$0.025 |
| Secret Manager | 10k acessos | ~$0.03 |

---

## Leitura seguinte

- [Azure](./03-azure.md)
- [Cloud Run serverless](../05-serverless/02-cloud-run.md)
- [Kubernetes (GKE)](../06-kubernetes/01-arquitetura.md)
