# RAG com Google Cloud Run

> Cloud Run como plataforma serverless para RAG: scale-to-zero, containers Docker, deploy contínuo e integração nativa com serviços GCP.

---

## Por que Cloud Run para RAG

- **Scale-to-zero:** sem tráfego = custo zero de computação
- **Sem gerenciar servidores:** apenas o container importa
- **Concorrência por instância:** diferente de Lambda, uma instância Cloud Run pode atender múltiplas requisições simultâneas (ideal para I/O bound como chamadas de LLM)
- **Timeout de até 60 min:** adequado para pipelines longos de ingestão

---

## Comparativo Lambda vs. Cloud Run

| Aspecto | AWS Lambda | Cloud Run |
|---|---|---|
| **Modelo de concorrência** | 1 request / instância | N requests / instância (configurável) |
| **Timeout máximo** | 15 min | 60 min |
| **Cold start** | 1–8s (container) | 1–4s |
| **Tamanho máximo container** | 10GB | 32GB |
| **VPC / rede privada** | Sim | Sim |
| **Escala a zero** | Sim | Sim |

---

## Estrutura do projeto

```
rag-cloudrun/
├── Dockerfile
├── requirements.txt
├── main.py
└── .dockerignore
```

---

## Dockerfile otimizado para Cloud Run

```dockerfile
FROM python:3.11-slim

# Variáveis de ambiente de boas práticas
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

WORKDIR /app

# Instalar dependências primeiro (cache de layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código
COPY main.py .

# Usuário não-root
RUN adduser --disabled-password --gecos "" appuser
USER appuser

# Cloud Run injeta $PORT — usar variável
CMD exec uvicorn main:app --host 0.0.0.0 --port $PORT
```

---

## main.py

```python
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from contextlib import asynccontextmanager
import os

from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_qdrant import Qdrant
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from qdrant_client import QdrantClient

pipeline = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    client = QdrantClient(
        url=os.environ["QDRANT_URL"],
        api_key=os.environ.get("QDRANT_API_KEY", "")
    )
    vectorstore = Qdrant(
        client=client,
        collection_name="base_conhecimento",
        embeddings=embeddings
    )
    retriever = vectorstore.as_retriever(search_kwargs={"k": 5})
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    prompt = ChatPromptTemplate.from_template("""
Responda à pergunta usando apenas o contexto abaixo.

Contexto: {context}
Pergunta: {question}
Resposta:""")
    pipeline["chain"] = (
        {"context": retriever | (lambda docs: "\n\n".join(d.page_content for d in docs)),
         "question": lambda x: x}
        | prompt | llm | StrOutputParser()
    )
    yield
    pipeline.clear()

app = FastAPI(title="RAG Cloud Run", lifespan=lifespan)
security = HTTPBearer(auto_error=False)
API_TOKEN = os.environ.get("API_TOKEN", "")

def verify_token(creds: HTTPAuthorizationCredentials = Depends(security)):
    if API_TOKEN and (not creds or creds.credentials != API_TOKEN):
        raise HTTPException(status_code=401, detail="Token inválido")

class QueryRequest(BaseModel):
    question: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/query", dependencies=[Depends(verify_token)])
def query(request: QueryRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Pergunta vazia")
    return {"answer": pipeline["chain"].invoke(request.question)}
```

---

## Deploy no Cloud Run

```bash
PROJECT_ID="seu-project-id"
REGION="us-central1"
SERVICE_NAME="rag-api"

# 1. Build com Cloud Build (sem Docker local)
gcloud builds submit \
  --tag "gcr.io/${PROJECT_ID}/${SERVICE_NAME}:latest" .

# 2. Deploy
gcloud run deploy $SERVICE_NAME \
  --image "gcr.io/${PROJECT_ID}/${SERVICE_NAME}:latest" \
  --region $REGION \
  --platform managed \
  --memory 1Gi \
  --cpu 1 \
  --concurrency 80 \        # requests simultâneos por instância
  --min-instances 0 \       # scale-to-zero
  --max-instances 10 \
  --timeout 120 \
  --no-allow-unauthenticated \   # API privada
  --set-secrets "OPENAI_API_KEY=openai-key:latest,API_TOKEN=api-token:latest" \
  --set-env-vars "QDRANT_URL=https://seu-cluster.qdrant.io"

# URL do serviço
gcloud run services describe $SERVICE_NAME \
  --region $REGION \
  --format "value(status.url)"
```

---

## Autenticação no Cloud Run

### Opção A: IAM (Google Identity)

```bash
# Serviço privado — apenas service accounts autorizadas
# No cliente:
TOKEN=$(gcloud auth print-identity-token)
curl -H "Authorization: Bearer $TOKEN" https://rag-api-xxx.run.app/query \
  -d '{"question": "teste"}'
```

### Opção B: Bearer token simples (API_TOKEN via Secret Manager)

Já implementado no código acima — mais simples para APIs consumidas por outros sistemas.

---

## Domínio customizado

```bash
# Mapear domínio customizado
gcloud run domain-mappings create \
  --service $SERVICE_NAME \
  --domain api.seudominio.com \
  --region $REGION

# Seguir as instruções para configurar DNS (CNAME para ghs.googlehosted.com)
```

---

## Deploy contínuo com Cloud Build

```yaml
# cloudbuild.yaml — CI/CD automático
steps:
  - name: "gcr.io/cloud-builders/docker"
    args: ["build", "-t", "gcr.io/$PROJECT_ID/rag-api:$COMMIT_SHA", "."]

  - name: "gcr.io/cloud-builders/docker"
    args: ["push", "gcr.io/$PROJECT_ID/rag-api:$COMMIT_SHA"]

  - name: "gcr.io/google.com/cloudsdktool/cloud-sdk"
    entrypoint: gcloud
    args:
      - run
      - deploy
      - rag-api
      - --image=gcr.io/$PROJECT_ID/rag-api:$COMMIT_SHA
      - --region=us-central1
      - --platform=managed

# Trigger: push na branch main → build e deploy automático
```

---

## Leitura seguinte

- [Vercel Edge Functions](./03-vercel-edge.md)
- [Kubernetes](../06-kubernetes/01-arquitetura.md)
