# RAG com AWS Lambda

> Deploy de um endpoint RAG como função serverless na AWS, com API Gateway e container Docker para contornar os limites de tamanho de pacote.

---

## Quando Lambda faz sentido para RAG

| Aspecto | Favorável | Desfavorável |
|---|---|---|
| **Tráfego** | Esporádico, imprevisível | Contínuo e alto volume |
| **Custo** | Paga só pelo uso | Cold start adiciona latência |
| **LLM** | API externa (OpenAI, Bedrock) | Modelos locais (muito grande para Lambda) |
| **Vector store** | Qdrant Cloud, Pinecone (externo) | Qdrant local (sem estado persistente) |
| **Latência** | Tolerável > 2s | Crítica < 500ms |

**Regra prática:** Lambda funciona bem para RAG quando o LLM é via API e o vector store é gerenciado externamente. Modelos locais (Ollama) não cabem em Lambda.

---

## Arquitetura

```
Cliente
  │
  ▼
API Gateway (HTTP API)
  │  → autenticação por API key
  ▼
Lambda (container Docker)
  │  → FastAPI handler
  ├── OpenAI API (LLM + embeddings)
  └── Pinecone / Qdrant Cloud (vector store externo)
```

---

## Lambda com container Docker (recomendado para RAG)

O pacote ZIP do Lambda tem limite de 250MB descomprimido — insuficiente para as dependências de RAG. Containers Docker (até 10GB) resolvem isso.

### Dockerfile para Lambda

```dockerfile
FROM public.ecr.aws/lambda/python:3.11

WORKDIR ${LAMBDA_TASK_ROOT}

# Dependências
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Código da aplicação
COPY app/ ./app/

# Handler do Lambda
CMD ["app.handler.lambda_handler"]
```

### requirements.txt

```
mangum          # adaptador ASGI → Lambda
fastapi
langchain
langchain-openai
langchain-qdrant
qdrant-client
python-dotenv
```

### app/handler.py

```python
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from mangum import Mangum
import os

from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_qdrant import Qdrant
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from qdrant_client import QdrantClient

# Variáveis de ambiente (do Lambda Environment / SSM Parameter Store)
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
QDRANT_URL = os.environ["QDRANT_URL"]
QDRANT_API_KEY = os.environ.get("QDRANT_API_KEY", "")
API_TOKEN = os.environ.get("API_TOKEN", "")

# Inicialização fora do handler → reutilização em warm invocations
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
client = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
vectorstore = Qdrant(
    client=client,
    collection_name="base_conhecimento",
    embeddings=embeddings
)
retriever = vectorstore.as_retriever(search_kwargs={"k": 5})
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

prompt = ChatPromptTemplate.from_template("""
Responda à pergunta usando apenas o contexto abaixo.
Se não encontrar a informação, diga que não está disponível.

Contexto: {context}
Pergunta: {question}
Resposta:""")

chain = (
    {"context": retriever | (lambda docs: "\n\n".join(d.page_content for d in docs)),
     "question": lambda x: x}
    | prompt
    | llm
    | StrOutputParser()
)

app = FastAPI(title="RAG Lambda")
security = HTTPBearer(auto_error=False)

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if API_TOKEN and (not credentials or credentials.credentials != API_TOKEN):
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
    answer = chain.invoke(request.question)
    return {"answer": answer}

# Handler do Lambda — Mangum adapta ASGI → Lambda event
lambda_handler = Mangum(app, lifespan="off")
```

---

## Build e deploy

```bash
# 1. Build e push para ECR
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
AWS_REGION="us-east-1"
ECR_REPO="rag-api"

aws ecr create-repository --repository-name $ECR_REPO --region $AWS_REGION

aws ecr get-login-password --region $AWS_REGION | \
  docker login --username AWS --password-stdin \
  "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"

docker build -t $ECR_REPO .
docker tag $ECR_REPO:latest \
  "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${ECR_REPO}:latest"
docker push \
  "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${ECR_REPO}:latest"

# 2. Criar função Lambda
aws lambda create-function \
  --function-name rag-api \
  --package-type Image \
  --code ImageUri="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${ECR_REPO}:latest" \
  --role "arn:aws:iam::${AWS_ACCOUNT_ID}:role/lambda-rag-role" \
  --timeout 120 \
  --memory-size 1024 \
  --environment "Variables={OPENAI_API_KEY=sk-...,QDRANT_URL=https://...}"

# 3. Criar HTTP API no API Gateway
aws apigatewayv2 create-api \
  --name rag-api-gateway \
  --protocol-type HTTP \
  --target "arn:aws:lambda:${AWS_REGION}:${AWS_ACCOUNT_ID}:function:rag-api"
```

---

## Mitigando cold start

Cold start em Lambda com container pode chegar a 3–8s. Estratégias:

```bash
# Provisioned Concurrency — mantém N instâncias aquecidas (custo fixo)
aws lambda put-provisioned-concurrency-config \
  --function-name rag-api \
  --qualifier LATEST \
  --provisioned-concurrent-executions 2
```

```python
# No código: inicializar conexões fora do handler (já feito acima)
# Isso garante reutilização em warm invocations

# Evitar: inicializar dentro do handler (cria conexão a cada invocação)
def lambda_handler(event, context):
    client = QdrantClient(...)  # ❌ nova conexão a cada call
```

---

## Lambda com Bedrock (sem chaves de API)

```python
from langchain_aws import ChatBedrock, BedrockEmbeddings

# IAM Role do Lambda com permissão bedrock:InvokeModel
llm = ChatBedrock(
    model_id="anthropic.claude-3-haiku-20240307-v1:0",
    region_name="us-east-1"
)

embeddings = BedrockEmbeddings(
    model_id="amazon.titan-embed-text-v2:0",
    region_name="us-east-1"
)
```

---

## Leitura seguinte

- [Cloud Run serverless](./02-cloud-run.md)
- [Vercel Edge Functions](./03-vercel-edge.md)
