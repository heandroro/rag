# RAG na AWS

> Deploy de um sistema RAG usando serviços gerenciados da AWS: EC2, ECS, Bedrock, OpenSearch, e RDS com pgvector.

---

## Opções de arquitetura na AWS

| Componente | Opção simples | Opção gerenciada | Opção serverless |
|---|---|---|---|
| **Computação** | EC2 | ECS/EKS | Lambda + API Gateway |
| **Vector Store** | Qdrant em EC2 | OpenSearch Serverless | Pinecone (externo) |
| **PostgreSQL + pgvector** | EC2 | RDS PostgreSQL | Aurora Serverless |
| **LLM** | OpenAI API | Amazon Bedrock | Bedrock + Lambda |
| **Embeddings** | OpenAI API | Bedrock Titan Embeddings | Bedrock |
| **Segredos** | .env | AWS Secrets Manager | Secrets Manager |
| **Logs** | arquivo | CloudWatch | CloudWatch |

---

## Arquitetura recomendada para MVP na AWS

```
Internet → API Gateway → Lambda (ou ECS Fargate) → Bedrock (Claude)
                                     │
                                     └── OpenSearch Serverless (vetores)
                                         ou RDS PostgreSQL + pgvector
```

---

## EC2 — Setup básico (mais simples, mais controle)

```bash
# Criar instância (via AWS CLI)
aws ec2 run-instances \
  --image-id ami-0c7217cdde317cfec \  # Ubuntu 22.04 us-east-1
  --instance-type t3.medium \
  --key-name minha-chave \
  --security-group-ids sg-xxxxxxxx \
  --subnet-id subnet-xxxxxxxx \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=rag-api}]'
```

Após isso, seguir o guia de [VPS com Gunicorn + Nginx](../03-vps-servidor-proprio/01-gunicorn-nginx.md).

---

## Amazon Bedrock — LLMs sem gerenciar infraestrutura

```python
from langchain_aws import ChatBedrock, BedrockEmbeddings
import boto3

# Autenticação via IAM Role (melhor prática em EC2/ECS)
# ou via variáveis de ambiente: AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY

llm = ChatBedrock(
    model_id="anthropic.claude-3-haiku-20240307-v1:0",
    region_name="us-east-1",
    model_kwargs={"temperature": 0, "max_tokens": 2048}
)

# Embeddings via Bedrock (Titan)
embeddings = BedrockEmbeddings(
    model_id="amazon.titan-embed-text-v2:0",
    region_name="us-east-1"
)

# Uso normal — mesmo protocolo do LangChain
answer = llm.invoke("Explique RAG em uma frase")
embedding = embeddings.embed_query("texto para vetorizar")
```

**Modelos disponíveis no Bedrock (verificar região):**
- Anthropic Claude 3 Haiku / Sonnet / Opus
- Amazon Titan Text / Embeddings
- Meta Llama 3
- Mistral AI

---

## RDS PostgreSQL com pgvector

```bash
# Criar instância RDS via CLI
aws rds create-db-instance \
  --db-instance-identifier rag-postgres \
  --db-instance-class db.t3.medium \
  --engine postgres \
  --engine-version 16.1 \
  --master-username raguser \
  --master-user-password "${DB_PASSWORD}" \
  --allocated-storage 20 \
  --vpc-security-group-ids sg-xxxxxxxx \
  --no-publicly-accessible
```

```sql
-- Após conectar: habilitar pgvector
CREATE EXTENSION IF NOT EXISTS vector;
```

```python
# Connection string para RDS
import os

RDS_ENDPOINT = os.environ["RDS_ENDPOINT"]  # do Secrets Manager
DB_PASSWORD = os.environ["DB_PASSWORD"]

connection = f"postgresql+psycopg://raguser:{DB_PASSWORD}@{RDS_ENDPOINT}:5432/ragdb"
```

---

## AWS Secrets Manager — gerenciar chaves com segurança

```python
import boto3
import json

def get_secret(secret_name: str, region: str = "us-east-1") -> dict:
    client = boto3.client("secretsmanager", region_name=region)
    response = client.get_secret_value(SecretId=secret_name)
    return json.loads(response["SecretString"])

# Uso no startup da aplicação
secrets = get_secret("rag/production")
OPENAI_API_KEY = secrets["OPENAI_API_KEY"]
DB_PASSWORD = secrets["DB_PASSWORD"]
```

**IAM Policy mínima necessária:**
```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["secretsmanager:GetSecretValue"],
    "Resource": "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:rag/*"
  }]
}
```

---

## ECS Fargate — containers sem gerenciar EC2

```yaml
# task-definition.json (simplificado)
{
  "family": "rag-api",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "512",
  "memory": "1024",
  "executionRoleArn": "arn:aws:iam::ACCOUNT:role/ecsTaskExecutionRole",
  "taskRoleArn": "arn:aws:iam::ACCOUNT:role/ragTaskRole",
  "containerDefinitions": [{
    "name": "rag-api",
    "image": "ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/rag-api:latest",
    "portMappings": [{"containerPort": 8000}],
    "secrets": [
      {"name": "OPENAI_API_KEY", "valueFrom": "arn:aws:secretsmanager:..."}
    ],
    "logConfiguration": {
      "logDriver": "awslogs",
      "options": {
        "awslogs-group": "/rag/api",
        "awslogs-region": "us-east-1",
        "awslogs-stream-prefix": "rag"
      }
    }
  }]
}
```

---

## Custos estimados (us-east-1)

| Componente | Configuração | Custo/mês |
|---|---|---|
| EC2 t3.medium | 730h | ~$33 |
| RDS t3.micro (PostgreSQL) | 730h | ~$25 |
| Bedrock Claude 3 Haiku | 1M tokens input | ~$0.25 |
| Bedrock Titan Embeddings | 1M tokens | ~$0.10 |
| CloudWatch Logs | 10GB/mês | ~$5 |

> Valores aproximados — usar a [Calculadora AWS](https://calculator.aws/) para estimativas precisas.

---

## Leitura seguinte

- [GCP](./02-gcp.md)
- [Azure](./03-azure.md)
- [Serverless com Lambda](../05-serverless/01-aws-lambda.md)
