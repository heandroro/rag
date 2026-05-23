# Ollama em Container

> Rodar Ollama (LLMs locais) dentro do Docker Compose, integrado com a API RAG.

---

## Docker Compose com Ollama

```yaml
version: "3.9"

services:
  # API RAG
  api:
    build: ./api
    ports:
      - "8000:8000"
    environment:
      - OLLAMA_BASE_URL=http://ollama:11434
      - QDRANT_URL=http://qdrant:6333
    depends_on:
      ollama:
        condition: service_healthy
      qdrant:
        condition: service_healthy
    restart: unless-stopped

  # Ollama — LLM local
  ollama:
    image: ollama/ollama:latest
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama   # modelos persistidos
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:11434/api/tags"]
      interval: 15s
      timeout: 10s
      retries: 10
      start_period: 30s             # tempo para inicializar
    restart: unless-stopped
    # Para GPU NVIDIA — descomentar:
    # deploy:
    #   resources:
    #     reservations:
    #       devices:
    #         - driver: nvidia
    #           count: all
    #           capabilities: [gpu]

  # Qdrant
  qdrant:
    image: qdrant/qdrant:latest
    volumes:
      - qdrant_data:/qdrant/storage
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:6333/healthz"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped

volumes:
  ollama_data:
  qdrant_data:
```

---

## Pré-carregar modelos no startup

O Ollama não baixa modelos automaticamente — é necessário puxá-los. Uma forma de automatizar:

### Opção A: Script de inicialização no serviço API

```python
# api/startup.py — executado antes de servir requests
import httpx
import os
import time

OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
MODELS = [
    "llama3.2",
    "nomic-embed-text"
]

def ensure_models():
    for model in MODELS:
        print(f"Verificando modelo {model}...")
        # Tentar gerar com o modelo (Ollama baixa automaticamente se não existir)
        response = httpx.post(
            f"{OLLAMA_URL}/api/pull",
            json={"name": model, "stream": False},
            timeout=600.0  # pull pode demorar
        )
        print(f"Modelo {model}: {response.status_code}")

if __name__ == "__main__":
    ensure_models()
```

### Opção B: Serviço init separado

```yaml
services:
  ollama-init:
    image: ollama/ollama:latest
    volumes:
      - ollama_data:/root/.ollama
    depends_on:
      ollama:
        condition: service_healthy
    entrypoint: >
      sh -c "
        ollama pull llama3.2 &&
        ollama pull nomic-embed-text &&
        echo 'Modelos prontos'
      "
    environment:
      - OLLAMA_HOST=http://ollama:11434
    restart: "no"    # roda uma vez e sai
```

---

## Integração na API com Ollama

```python
from langchain_ollama import ChatOllama, OllamaEmbeddings
import os

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

llm = ChatOllama(
    model="llama3.2",
    base_url=OLLAMA_BASE_URL,
    temperature=0,
    num_ctx=4096    # tamanho do contexto
)

embeddings = OllamaEmbeddings(
    model="nomic-embed-text",
    base_url=OLLAMA_BASE_URL
)
```

---

## Ollama com GPU NVIDIA

**Pré-requisitos no host:**
1. Drivers NVIDIA instalados (`nvidia-smi` deve funcionar)
2. [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html)

```bash
# Verificar se o host tem GPU acessível ao Docker
docker run --rm --gpus all nvidia/cuda:11.6.2-base-ubuntu20.04 nvidia-smi
```

```yaml
# Adicionar ao serviço ollama no docker-compose.yml
deploy:
  resources:
    reservations:
      devices:
        - driver: nvidia
          count: all          # ou count: 1 para limitar
          capabilities: [gpu]
```

---

## Ollama no macOS com Apple Silicon

No Mac com M1/M2/M3, o Ollama usa Metal (GPU integrada) automaticamente — sem configuração Docker especial. 

**Recomendação para Mac:** rode Ollama diretamente no host (`brew install ollama`) em vez de container, pois o Docker no Mac não tem acesso ao Metal. A API local estará em `http://host.docker.internal:11434` a partir dos containers.

```yaml
# No docker-compose.yml para acessar Ollama no host Mac
services:
  api:
    environment:
      - OLLAMA_BASE_URL=http://host.docker.internal:11434
```

---

## Monitorando o uso de recursos

```bash
# CPU e memória
docker stats ollama

# Logs do Ollama (útil para ver se GPU está sendo usada)
docker compose logs -f ollama | grep -i "gpu\|cuda\|metal"
```

---

## Leitura seguinte

- [VPS com Gunicorn + Nginx](../03-vps-servidor-proprio/01-gunicorn-nginx.md)
- [Cloud managed (AWS/GCP)](../04-cloud/01-aws.md)
