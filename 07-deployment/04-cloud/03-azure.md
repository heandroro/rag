# RAG no Microsoft Azure

> Deploy de sistemas RAG usando serviços gerenciados do Azure: Azure Container Apps, Azure OpenAI, Azure AI Search, e PostgreSQL Flexible Server com pgvector.

---

## Opções de arquitetura no Azure

| Componente | Simples | Gerenciado | Serverless |
|---|---|---|---|
| **Computação** | Azure VM | AKS | Azure Container Apps |
| **Vector Store** | Qdrant em VM | Azure AI Search | Azure AI Search |
| **PostgreSQL + pgvector** | VM | PostgreSQL Flexible Server | — |
| **LLM** | OpenAI API | Azure OpenAI Service | Azure OpenAI |
| **Embeddings** | OpenAI API | Azure OpenAI Embeddings | Azure OpenAI |
| **Segredos** | .env | Azure Key Vault | Key Vault |

---

## Azure OpenAI Service — LLMs com conformidade Azure

Azure OpenAI permite usar modelos OpenAI (GPT-4o, text-embedding-3) dentro da infraestrutura Azure, atendendo requisitos de compliance (dados não saem da região).

```python
from langchain_openai import AzureChatOpenAI, AzureOpenAIEmbeddings
import os

# Configurar via variáveis de ambiente ou Key Vault
llm = AzureChatOpenAI(
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],      # https://SEU-RECURSO.openai.azure.com/
    azure_deployment=os.environ["AZURE_OPENAI_DEPLOYMENT"],  # nome do deployment (ex: gpt-4o)
    api_key=os.environ["AZURE_OPENAI_API_KEY"],
    api_version="2024-02-01",
    temperature=0
)

embeddings = AzureOpenAIEmbeddings(
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
    azure_deployment="text-embedding-3-small",    # nome do seu deployment de embedding
    api_key=os.environ["AZURE_OPENAI_API_KEY"],
    api_version="2024-02-01"
)

# Uso idêntico ao OpenAI padrão
response = llm.invoke("Explique RAG")
vector = embeddings.embed_query("texto")
```

---

## Azure Container Apps — containers serverless

Container Apps é o equivalente Azure do Cloud Run — containers sem gerenciar VMs.

```bash
# Login e setup
az login
az group create --name rag-rg --location brazilsouth

# Criar Container Apps environment
az containerapp env create \
  --name rag-env \
  --resource-group rag-rg \
  --location brazilsouth

# Deploy do container
az containerapp create \
  --name rag-api \
  --resource-group rag-rg \
  --environment rag-env \
  --image seu-registry.azurecr.io/rag-api:latest \
  --cpu 0.5 \
  --memory 1.0Gi \
  --min-replicas 0 \
  --max-replicas 10 \
  --ingress external \
  --target-port 8000 \
  --secrets "openai-key=VALOR_DA_CHAVE" \
  --env-vars "AZURE_OPENAI_API_KEY=secretref:openai-key"
```

---

## Azure AI Search — vector store gerenciado

Azure AI Search suporta vetores nativamente e oferece busca híbrida (semântica + palavra-chave):

```python
from langchain_community.vectorstores import AzureSearch
from langchain_openai import AzureOpenAIEmbeddings
import os

vector_store = AzureSearch(
    azure_search_endpoint=os.environ["AZURE_SEARCH_ENDPOINT"],
    azure_search_key=os.environ["AZURE_SEARCH_KEY"],
    index_name="rag-index",
    embedding_function=embeddings.embed_query,
    # Habilitar busca híbrida
    semantic_configuration_name="my-semantic-config"
)

# Adicionar documentos
vector_store.add_documents(chunks)

# Busca híbrida (vetorial + keyword)
docs = vector_store.hybrid_search("minha query", k=5)
```

---

## PostgreSQL Flexible Server com pgvector

```bash
# Criar PostgreSQL Flexible Server
az postgres flexible-server create \
  --name rag-postgres \
  --resource-group rag-rg \
  --location brazilsouth \
  --admin-user raguser \
  --admin-password "${DB_PASSWORD}" \
  --sku-name Standard_B2s \
  --tier Burstable \
  --public-access None    # só acesso via rede privada (recomendado)

# Habilitar extensão pgvector
az postgres flexible-server parameter set \
  --resource-group rag-rg \
  --server-name rag-postgres \
  --name azure.extensions \
  --value VECTOR
```

---

## Azure Key Vault — gerenciar segredos

```python
from azure.identity import DefaultAzureCredential, ManagedIdentityCredential
from azure.keyvault.secrets import SecretClient

# Em produção (VM/Container Apps): usa Managed Identity automaticamente
credential = DefaultAzureCredential()

KEY_VAULT_URL = "https://meu-keyvault.vault.azure.net/"
client = SecretClient(vault_url=KEY_VAULT_URL, credential=credential)

def get_secret(name: str) -> str:
    return client.get_secret(name).value

OPENAI_API_KEY = get_secret("openai-api-key")
DB_PASSWORD = get_secret("db-password")
```

---

## Managed Identity — autenticação sem chaves hardcoded

Em vez de armazenar credenciais, assigne um Managed Identity ao Container App/VM:

```bash
# Criar user-assigned managed identity
az identity create --name rag-identity --resource-group rag-rg

# Atribuir ao Container App
az containerapp identity assign \
  --name rag-api \
  --resource-group rag-rg \
  --user-assigned /subscriptions/.../resourceGroups/rag-rg/providers/Microsoft.ManagedIdentity/userAssignedIdentities/rag-identity

# Dar permissão de leitura ao Key Vault
az keyvault set-policy \
  --name meu-keyvault \
  --object-id OBJECT_ID_DA_IDENTITY \
  --secret-permissions get list
```

---

## Custos estimados (Brazil South)

| Componente | Configuração | Custo/mês |
|---|---|---|
| Container Apps | 1M requests × 0.5 vCPU | ~$5–30 |
| PostgreSQL Burstable B2s | 730h | ~$40 |
| Azure OpenAI GPT-4o-mini | 1M tokens input | ~$0.15 |
| Azure OpenAI Embeddings | 1M tokens | ~$0.02 |
| AI Search (Basic) | 1 unidade | ~$75 |

---

## Leitura seguinte

- [Serverless AWS Lambda](../05-serverless/01-aws-lambda.md)
- [Serverless Cloud Run](../05-serverless/02-cloud-run.md)
- [Segurança e LGPD](../../08-seguranca/02-boas-praticas.md)
