# Guia de Escolha de Deployment

> Qual estratégia de deployment usar para seu sistema RAG — decisão guiada por 6 dimensões.

---

## As 6 dimensões de decisão

```
1. Onde seus dados podem estar?
   └── Só no Brasil / on-premise / nuvem OK

2. Qual o volume esperado?
   └── < 100 req/dia | 100–10.000/dia | > 10.000/dia

3. Você tem equipe DevOps/infra?
   └── Não | Sim parcial | Sim full

4. Qual é o orçamento?
   └── Zero | Baixo (<$100/mês) | Médio (<$1.000/mês) | Alto

5. GPU é necessária? (modelos locais)
   └── Não | Sim — desenvolvimento | Sim — produção

6. Qual é a escala de crescimento esperada?
   └── Estável | Cresce gradual | Pode viralizar
```

---

## Matriz de decisão rápida

| Cenário | Recomendação | Detalhes |
|---|---|---|
| Desenvolvimento local, 1 dev | Python venv local | [→ 01-local](./01-local/01-python-venv.md) |
| Dados sensíveis, sem nuvem | VPS própria + Docker | [→ 02-docker](./02-docker/01-docker-compose-basico.md) |
| MVP rápido, budget limitado | VPS + Docker Compose | [→ 03-vps](./03-vps-servidor-proprio/01-gunicorn-nginx.md) |
| SaaS com dados não-críticos | Cloud gerenciado (AWS/GCP) | [→ 04-cloud](./04-cloud/01-aws.md) |
| API com tráfego esporádico | Serverless | [→ 05-serverless](./05-serverless/01-aws-lambda.md) |
| Produto grande, múltiplas equipes | Kubernetes | [→ 06-kubernetes](./06-kubernetes/01-arquitetura.md) |

---

## Árvore de decisão detalhada

```
Os dados podem sair da sua infraestrutura?
│
├── NÃO (dados sensíveis, compliance, LGPD estrito)
│   │
│   └── Tem servidor/VPS dedicado?
│       ├── NÃO → Python venv local (desenvolvimento)
│       │         [01-local/01-python-venv.md]
│       │
│       └── SIM → Docker Compose no servidor
│                 [03-vps-servidor-proprio/]
│
└── SIM (dados podem ir para nuvem)
    │
    ├── Tráfego é previsível e contínuo?
    │   │
    │   ├── SIM → Cloud gerenciado (EC2/GCE + serviços managed)
    │   │         [04-cloud/]
    │   │
    │   └── NÃO (esporádico, event-driven)
    │         └── Serverless (Lambda/Cloud Run)
    │               [05-serverless/]
    │
    └── Produto grande, múltiplas equipes, microserviços?
          └── Kubernetes
                [06-kubernetes/]
```

---

## Componentes e onde cada um roda

Um sistema RAG típico tem:

| Componente | Local | Docker | VPS | Cloud | Serverless | K8s |
|---|---|---|---|---|---|---|
| **API RAG (FastAPI/Flask)** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Vector DB (Chroma/Qdrant)** | ✅ arquivo | ✅ container | ✅ container | Managed | ❌ (stateful) | ✅ PVC |
| **pgvector** | ✅ local PG | ✅ container | ✅ container | RDS/Supabase | ❌ | ✅ |
| **LLM (API)** | OpenAI API | OpenAI API | OpenAI API | OpenAI/Bedrock | OpenAI API | OpenAI API |
| **LLM (local, Ollama)** | ✅ (GPU útil) | ✅ (GPU útil) | ✅ (GPU útil) | ✅ (GPU req) | ❌ | ✅ GPU node |
| **Embedding model** | ✅ | ✅ | ✅ | API ou local | API | ✅ |
| **Reverse proxy (Nginx)** | ❌ | ✅ | ✅ | Load Balancer | ❌ (gerenciado) | Ingress |

---

## Custo estimado por estratégia

| Estratégia | Custo infra/mês | Custo LLM/mês (100 req/dia) | Total estimado |
|---|---|---|---|
| Local (dev) | $0 | Variável (API ou $0 Ollama) | $0–50 |
| VPS + Docker (MVP) | $20–80 | $20–100 | $40–180 |
| Cloud gerenciado | $100–500 | $20–200 | $120–700 |
| Serverless | Pay-per-use ~$10–50 | $20–100 | $30–150 |
| Kubernetes (prod) | $300–2.000+ | $50–500 | $350–2.500+ |

> Valores em USD, muito variáveis. Use as calculadoras de cada provedor para estimativas precisas.

---

## Checklist antes de fazer deploy

- [ ] Variáveis sensíveis (API keys, senhas) estão em variáveis de ambiente ou secret manager?
- [ ] O endpoint da API tem autenticação?
- [ ] Rate limiting está configurado?
- [ ] Health check está implementado?
- [ ] Logs estruturados estão ativos?
- [ ] Backup do vector store está planejado?
- [ ] HTTPS está habilitado?
- [ ] Teste de carga foi feito com o tráfego esperado?

---

## Leitura seguinte por estratégia

- [Python venv local](./01-local/01-python-venv.md)
- [Ollama local](./01-local/02-ollama-local.md)
- [Docker Compose básico](./02-docker/01-docker-compose-basico.md)
- [VPS com Nginx](./03-vps-servidor-proprio/01-gunicorn-nginx.md)
- [AWS](./04-cloud/01-aws.md)
- [Serverless (Cloud Run)](./05-serverless/02-cloud-run.md)
- [Kubernetes](./06-kubernetes/01-arquitetura.md)
