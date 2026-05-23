# Árvore de Decisão — Qual abordagem RAG usar

> Use este documento para tomar decisões rápidas sobre arquitetura, tecnologia e nível de complexidade do seu RAG. Responda às perguntas em ordem.

---

## Etapa 0 — Você precisa de RAG?

```
Seu problema é de CONHECIMENTO (o modelo não sabe o quê responder)?
├── SIM → Continue para Etapa 1
└── NÃO — é de COMPORTAMENTO (o modelo não sabe como responder)?
    └── Considere fine-tuning antes de RAG
        (mas lembre: fine-tuning + RAG é a combinação mais poderosa)
```

---

## Etapa 1 — Escopo da base de conhecimento

```
Quantos documentos você precisa indexar?

├── Menos de 50 documentos e cabem no contexto do LLM?
│   └── Considere context stuffing — mais simples, sem infraestrutura
│       (Gemini 1.5 Pro: 1M tokens; Claude 3: 200k tokens)
│
├── 50 a 50.000 documentos
│   └── RAG com banco vetorial local (Chroma, FAISS) ou hospedado (Qdrant, pgvector)
│       → Continue para Etapa 2
│
└── Mais de 50.000 documentos
    └── RAG com banco vetorial gerenciado (Pinecone, Qdrant Cloud, OpenSearch)
        Atenção: planeje sharding e estratégia de índice
        → Continue para Etapa 2
```

---

## Etapa 2 — Privacidade e localidade dos dados

```
Os dados podem sair da sua infraestrutura?

├── SIM — podem ir para APIs externas (OpenAI, Pinecone, etc.)
│   └── Use qualquer provider de embedding e vector store
│       → Continue para Etapa 3
│
└── NÃO — dados sensíveis, LGPD/GDPR, ambiente air-gapped
    └── Use APENAS soluções auto-hospedadas:
        ├── LLM: Ollama (local), vLLM, LM Studio, ou modelos open-source
        ├── Embeddings: nomic-embed-text, bge-m3 via Ollama ou SentenceTransformers
        └── Vector store: Chroma (local), FAISS, Qdrant (Docker), pgvector (seu Postgres)
        → Continue para Etapa 4 (deployment local/Docker)
```

---

## Etapa 3 — Complexidade das queries

```
Que tipo de perguntas os usuários vão fazer?

├── Perguntas diretas com resposta em um único trecho
│   └── RAG Básico (Nível 1) — VectorStoreIndex (LlamaIndex) ou RetrievalQA (LangChain)
│
├── Perguntas com linguagem técnica, siglas, nomes próprios específicos
│   └── RAG com Hybrid Search (Nível 3)
│       → Combine busca vetorial (dense) + BM25 (sparse)
│       → [01 Hybrid Search](../05-tecnicas-avancadas/01-hybrid-search.md)
│
├── Perguntas complexas que cruzam múltiplas partes do documento
│   └── RAG com Sub-Question Engine (LlamaIndex) ou Multi-Query Retriever (LangChain)
│       → [04 Multi-Query](../05-tecnicas-avancadas/04-multi-query.md)
│       → [05 Sub-Question Engine](../05-tecnicas-avancadas/05-sub-question-engine.md)
│
├── Perguntas que envolvem múltiplas bases de dados ou fontes diferentes
│   └── RAG com Query Routing
│       → [03 Query Routing](../05-tecnicas-avancadas/03-query-routing.md)
│
└── Workflows dinâmicos onde a necessidade de busca não é previsível
    └── Agentic RAG
        → [07 Agentic RAG](../05-tecnicas-avancadas/07-agentic-rag.md)
```

---

## Etapa 4 — Onde implantar

```
Qual é o seu cenário de deployment?

├── Desenvolvimento e prototipação local
│   └── Python venv + Chroma/FAISS + Ollama (se dados privados) ou OpenAI
│       → [01-local / Python venv](../07-deployment/01-local/01-python-venv.md)
│
├── Demo, MVP ou ambiente compartilhado com poucos usuários
│   └── Docker Compose (tudo em contêineres, portátil)
│       → [02-docker / Docker Compose básico](../07-deployment/02-docker/01-docker-compose-basico.md)
│
├── Produto em produção com controle total da infraestrutura
│   └── VPS ou servidor próprio (Gunicorn + Nginx + systemd)
│       → [03-vps / Gunicorn + Nginx](../07-deployment/03-vps-servidor-proprio/01-gunicorn-nginx.md)
│
├── Escala gerenciada sem ops (foco no produto, não na infra)
│   ├── AWS → [04-cloud / AWS](../07-deployment/04-cloud/01-aws.md)
│   ├── GCP → [04-cloud / GCP](../07-deployment/04-cloud/02-gcp.md)
│   └── Azure → [04-cloud / Azure](../07-deployment/04-cloud/03-azure.md)
│
├── Tráfego esporádico, custo zero quando ocioso
│   ├── AWS Lambda → [05-serverless / Lambda](../07-deployment/05-serverless/01-aws-lambda.md)
│   ├── Google Cloud Run → [05-serverless / Cloud Run](../07-deployment/05-serverless/02-cloud-run.md)
│   └── Vercel Edge → [05-serverless / Vercel](../07-deployment/05-serverless/03-vercel-edge.md)
│
└── Alta escala com múltiplos serviços e equipe de plataforma
    └── Kubernetes
        → [06-kubernetes / Arquitetura](../07-deployment/06-kubernetes/01-arquitetura.md)
```

---

## Etapa 5 — Qual framework usar

```
Qual é seu critério principal?

├── Máxima flexibilidade em RAG (sub-queries, índices hierárquicos, pipelines complexos)
│   └── LlamaIndex
│       → [01 LlamaIndex](../04-frameworks/01-llamaindex.md)
│
├── Ecossistema amplo, integrações com ferramentas e agentes
│   └── LangChain
│       → [02 LangChain](../04-frameworks/02-langchain.md)
│
├── Time não-técnico ou prototipação visual rápida
│   └── Dify.ai (low-code)
│       → [03 Comparativo de frameworks](../04-frameworks/03-comparativo.md)
│
└── Controle total sem framework (implementação própria)
    └── Use as bibliotecas diretamente:
        openai + chromadb + pypdf + sentence-transformers
```

---

## Etapa 6 — Qual banco vetorial

```
├── Desenvolvimento local, zero configuração
│   └── ChromaDB (in-memory ou persistente em disco)
│
├── Já tenho PostgreSQL em produção
│   └── pgvector (extensão do Postgres — reutiliza infra existente)
│       → [Supabase + pgvector](../07-deployment/02-docker/02-qdrant-pgvector.md)
│
├── Produção, busca vetorial como serviço gerenciado, escala alta
│   └── Pinecone (serverless, pay per query)
│
├── Auto-hospedado com performance e filtros avançados
│   └── Qdrant (Docker ou Qdrant Cloud)
│
├── Open-source com schema flexível e multimodalidade
│   └── Weaviate
│
└── Máxima performance, controle total, já uso Python científico
    └── FAISS (Facebook AI Similarity Search) — sem servidor, biblioteca pura
```

---

## Resumo das combinações mais comuns

| Cenário | LLM | Embeddings | Vector Store | Framework |
|---|---|---|---|---|
| Prototipação rápida | OpenAI GPT-4o | text-embedding-3-small | ChromaDB local | LlamaIndex ou LangChain |
| Produção cloud AWS | Bedrock Claude | Bedrock Titan | RDS pgvector | LangChain |
| Dados privados (air-gap) | Ollama (Llama3) | nomic-embed (Ollama) | Qdrant Docker | LlamaIndex |
| Startup SaaS | OpenAI GPT-4o | text-embedding-3-small | Pinecone | LangChain |
| Enterprise self-hosted | Ollama ou vLLM | bge-m3 | pgvector ou Qdrant | LlamaIndex |
| MVP sem ops | OpenAI | text-embedding-3-small | Supabase (pgvector) | LangChain |

---

## Leitura seguinte

- [07-deployment / Guia de escolha](../07-deployment/00-guia-de-escolha.md)
- [03 Bancos vetoriais — quando usar cada um](../03-bancos-vetoriais/03-quando-usar-cada-um.md)
- [04 Frameworks — comparativo](../04-frameworks/03-comparativo.md)
