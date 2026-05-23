# Docker Compose — Setup Básico

> Stack completa de RAG com Docker Compose: API Python + Qdrant (ou pgvector) + Nginx, pronta para desenvolvimento e staging.

---

## Quando usar

- Replicar o ambiente de produção localmente
- Deploy em VPS sem Kubernetes
- Equipe precisa do mesmo ambiente sem conflitos de dependência
- Subir toda a stack com um único comando

---

## Estrutura do projeto

```
rag-docker/
├── docker-compose.yml
├── docker-compose.prod.yml     # overrides para produção
├── .env                        # variáveis (não versionar)
├── .env.example                # template para o time
├── api/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py                 # FastAPI app
│   └── ingest.py
├── nginx/
│   └── nginx.conf
└── data/
    └── docs/                   # documentos para ingestão
```

---

## docker-compose.yml

```yaml
version: "3.9"

services:
  # API RAG
  api:
    build: ./api
    ports:
      - "8000:8000"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - QDRANT_URL=http://qdrant:6333
      - ENVIRONMENT=development
    volumes:
      - ./api:/app              # hot reload em dev
      - ./data:/data
    depends_on:
      qdrant:
        condition: service_healthy
    restart: unless-stopped

  # Vector store
  qdrant:
    image: qdrant/qdrant:latest
    ports:
      - "6333:6333"             # REST API
      - "6334:6334"             # gRPC
    volumes:
      - qdrant_data:/qdrant/storage
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:6333/healthz"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped

  # Reverse proxy (opcional em dev, obrigatório em prod)
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/conf.d/default.conf:ro
    depends_on:
      - api
    restart: unless-stopped

volumes:
  qdrant_data:
```

---

## api/Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Instalar dependências primeiro (cache layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código
COPY . .

# Usuário não-root para segurança
RUN adduser --disabled-password --gecos "" appuser
USER appuser

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## api/main.py

```python
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from contextlib import asynccontextmanager
import os

from langchain_qdrant import Qdrant
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from qdrant_client import QdrantClient

# Configuração via variáveis de ambiente
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
API_TOKEN = os.getenv("API_TOKEN", "")   # token de autenticação simples

# Setup do pipeline (lazy init no lifespan)
pipeline = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    client = QdrantClient(url=QDRANT_URL)
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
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
    
    pipeline["chain"] = (
        {"context": retriever | (lambda docs: "\n\n".join(d.page_content for d in docs)),
         "question": lambda x: x}
        | prompt
        | llm
        | StrOutputParser()
    )
    yield
    pipeline.clear()

app = FastAPI(title="RAG API", lifespan=lifespan)

# Autenticação simples por Bearer token
security = HTTPBearer(auto_error=False)

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if API_TOKEN and (not credentials or credentials.credentials != API_TOKEN):
        raise HTTPException(status_code=401, detail="Token inválido")

class QueryRequest(BaseModel):
    question: str

class QueryResponse(BaseModel):
    answer: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/query", response_model=QueryResponse, dependencies=[Depends(verify_token)])
async def query(request: QueryRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Pergunta não pode ser vazia")
    answer = pipeline["chain"].invoke(request.question)
    return QueryResponse(answer=answer)
```

---

## nginx/nginx.conf

```nginx
server {
    listen 80;
    server_name _;

    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/m;

    location / {
        limit_req zone=api burst=20 nodelay;
        proxy_pass http://api:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 120s;

        # Não expor informações do servidor
        proxy_hide_header X-Powered-By;
    }
}
```

---

## .env.example

```bash
# Copie para .env e preencha
OPENAI_API_KEY=sk-...
API_TOKEN=seu-token-secreto-aqui
```

---

## Comandos úteis

```bash
# Subir a stack
docker compose up -d

# Ver logs
docker compose logs -f api

# Executar ingestão dentro do container
docker compose exec api python ingest.py

# Parar sem destruir volumes
docker compose stop

# Destruir tudo (incluindo volumes — cuidado!)
docker compose down -v

# Rebuild após mudanças no Dockerfile
docker compose up -d --build api
```

---

## Leitura seguinte

- [Qdrant e pgvector em Docker](./02-qdrant-pgvector.md)
- [Ollama em container](./03-ollama-em-container.md)
- [VPS com Nginx + HTTPS](../03-vps-servidor-proprio/01-gunicorn-nginx.md)
