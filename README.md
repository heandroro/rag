# RAG — Guia Completo de Implementação

> Documentação de referência em PT-BR para tomar as melhores decisões ao implementar Retrieval-Augmented Generation (RAG) em qualquer ambiente: local, Docker, VPS, cloud gerenciada, serverless ou Kubernetes.

---

## Como usar este repositório

Se você está começando do zero, leia os módulos **00 → 06** em ordem para construir o conhecimento base.  
Se você já conhece RAG e quer decidir onde implantar, vá direto para:

- **[Árvore de decisão geral](./00-conceitos-fundamentais/04-arvore-de-decisao.md)** — qual abordagem de RAG usar
- **[Guia de escolha de deployment](./07-deployment/00-guia-de-escolha.md)** — onde e como implantar

---

## Índice

### 00 — Conceitos Fundamentais
| Arquivo | Descrição |
|---|---|
| [01 O que é RAG](./00-conceitos-fundamentais/01-o-que-e-rag.md) | Definição, história e os 4 componentes do pipeline |
| [02 Quando usar RAG](./00-conceitos-fundamentais/02-quando-usar-rag.md) | RAG vs. fine-tuning vs. context stuffing — quando cada um faz sentido |
| [03 Anatomia do pipeline](./00-conceitos-fundamentais/03-anatomia-do-pipeline.md) | Walkthrough detalhado de cada etapa com diagrama |
| [04 Árvore de decisão](./00-conceitos-fundamentais/04-arvore-de-decisao.md) | Flowchart para escolher a abordagem certa para seu caso |

### 01 — Embeddings
| Arquivo | Descrição |
|---|---|
| [01 O que são embeddings](./01-embeddings/01-o-que-sao-embeddings.md) | Conceito matemático, espaço vetorial e similaridade |
| [02 Modelos de embedding](./01-embeddings/02-modelos-de-embedding.md) | OpenAI, BGE, E5, Nomic, Ollama — como escolher |
| [03 Comparativo de modelos](./01-embeddings/03-comparativo-modelos.md) | Tabela com custo, dimensão, contexto máximo e qualidade |

### 02 — Chunking
| Arquivo | Descrição |
|---|---|
| [01 Por que chunking](./02-chunking/01-por-que-chunking.md) | O problema do tamanho e a janela de contexto dos embeddings |
| [02 Estratégias](./02-chunking/02-estrategias.md) | Fixed-size, Recursive, Sentence, Semantic e Contextual (Anthropic) |
| [03 Guia de escolha](./02-chunking/03-guia-de-escolha.md) | Perguntas-chave para decidir a estratégia e o tamanho ideal |

### 03 — Bancos Vetoriais
| Arquivo | Descrição |
|---|---|
| [01 Conceitos](./03-bancos-vetoriais/01-conceitos.md) | ANN, HNSW, índices, namespaces e filtros de metadados |
| [02 Comparativo](./03-bancos-vetoriais/02-comparativo.md) | Pinecone × pgvector × Chroma × FAISS × Qdrant × Weaviate |
| [03 Quando usar cada um](./03-bancos-vetoriais/03-quando-usar-cada-um.md) | Guia de decisão por cenário de uso e infraestrutura |

### 04 — Frameworks
| Arquivo | Descrição |
|---|---|
| [01 LlamaIndex](./04-frameworks/01-llamaindex.md) | Arquitetura, abstrações principais, pontos fortes |
| [02 LangChain](./04-frameworks/02-langchain.md) | LCEL, chains, retrievers e pontos fortes |
| [03 Comparativo](./04-frameworks/03-comparativo.md) | LlamaIndex vs. LangChain vs. Dify (low-code) — quando usar cada um |

### 05 — Técnicas Avançadas
| Arquivo | Descrição |
|---|---|
| [01 Hybrid Search](./05-tecnicas-avancadas/01-hybrid-search.md) | Combinando busca semântica (dense) + lexical (sparse) |
| [02 Reranking](./05-tecnicas-avancadas/02-reranking.md) | Cross-encoders e modelos de reranking para aumentar precisão |
| [03 Query Routing](./05-tecnicas-avancadas/03-query-routing.md) | Roteamento de perguntas para diferentes índices ou ferramentas |
| [04 Multi-Query Retriever](./05-tecnicas-avancadas/04-multi-query.md) | Geração de variações da query para aumentar recall |
| [05 Sub-Question Engine](./05-tecnicas-avancadas/05-sub-question-engine.md) | Decomposição de perguntas complexas (LlamaIndex) |
| [06 HyDE](./05-tecnicas-avancadas/06-hyde.md) | Hypothetical Document Embeddings — buscar pelo documento imaginado |
| [07 Agentic RAG](./05-tecnicas-avancadas/07-agentic-rag.md) | RAG com agentes que decidem quando e como recuperar |

### 06 — Avaliação
| Arquivo | Descrição |
|---|---|
| [01 Métricas RAGAS](./06-avaliacao/01-metricas-ragas.md) | Faithfulness, Answer Relevancy, Context Recall, Context Precision |
| [02 Como avaliar](./06-avaliacao/02-como-avaliar.md) | Montando um conjunto de avaliação ground-truth e iterando |

### 07 — Deployment
| Arquivo | Descrição |
|---|---|
| **[00 Guia de escolha](./07-deployment/00-guia-de-escolha.md)** | **Matriz de decisão: qual cenário de deployment usar** |
| [01-local / Python venv](./07-deployment/01-local/01-python-venv.md) | Setup local sem contêiner — desenvolvimento e prototipação |
| [01-local / Ollama](./07-deployment/01-local/02-ollama-local.md) | LLM e embeddings 100% locais com Ollama |
| [01-local / Chroma e FAISS](./07-deployment/01-local/03-chroma-faiss-local.md) | Bancos vetoriais locais sem servidor externo |
| [02-docker / Docker Compose básico](./07-deployment/02-docker/01-docker-compose-basico.md) | Stack completa de RAG em contêineres |
| [02-docker / Qdrant e pgvector](./07-deployment/02-docker/02-qdrant-pgvector.md) | Bancos vetoriais em Docker |
| [02-docker / Ollama em container](./07-deployment/02-docker/03-ollama-em-container.md) | LLM local dentro do Docker Compose |
| [03-vps / Gunicorn + Nginx](./07-deployment/03-vps-servidor-proprio/01-gunicorn-nginx.md) | Servidor de aplicação Python + proxy reverso |
| [03-vps / Systemd](./07-deployment/03-vps-servidor-proprio/02-systemd-servico.md) | Serviço gerenciado pelo sistema operacional |
| [03-vps / HTTPS + Certbot](./07-deployment/03-vps-servidor-proprio/03-https-certbot.md) | TLS gratuito com Let's Encrypt |
| [04-cloud / AWS](./07-deployment/04-cloud/01-aws.md) | Bedrock + RDS pgvector / OpenSearch Serverless |
| [04-cloud / GCP](./07-deployment/04-cloud/02-gcp.md) | Vertex AI + Cloud SQL pgvector |
| [04-cloud / Azure](./07-deployment/04-cloud/03-azure.md) | Azure OpenAI + Azure AI Search |
| [05-serverless / AWS Lambda](./07-deployment/05-serverless/01-aws-lambda.md) | Cold start, limites e padrões para RAG sem servidor |
| [05-serverless / Cloud Run](./07-deployment/05-serverless/02-cloud-run.md) | Contêiner stateless gerenciado no GCP |
| [05-serverless / Vercel Edge](./07-deployment/05-serverless/03-vercel-edge.md) | RAG no edge — casos de uso e restrições |
| [06-kubernetes / Arquitetura](./07-deployment/06-kubernetes/01-arquitetura.md) | Pods, serviços e volumes para RAG em k8s |
| [06-kubernetes / Helm](./07-deployment/06-kubernetes/02-helm-exemplo.md) | Exemplo de chart com Deployment, Service e ConfigMap |

### 08 — Segurança
| Arquivo | Descrição |
|---|---|
| [01 RLS com pgvector](./08-seguranca/01-rls-pgvector.md) | Row Level Security — acesso por usuário ao banco vetorial |
| [02 Boas práticas](./08-seguranca/02-boas-praticas.md) | Gerenciamento de segredos, rate limiting, OWASP aplicado a RAG |

### 09 — Casos de Uso
| Arquivo | Descrição |
|---|---|
| [01 Chatbot sobre documentos](./09-casos-de-uso/01-chatbot-documentos.md) | Arquitetura e decisões para um Q&A sobre PDFs e wikis internos |
| [02 Busca semântica corporativa](./09-casos-de-uso/02-busca-semantica.md) | Indexação de grande volume e busca em tempo real |
| [03 Agente RAG autônomo](./09-casos-de-uso/03-agente-rag.md) | Agente que decide quando recuperar, de onde e como usar |

### 10 — Referências
| Arquivo | Descrição |
|---|---|
| [01 Links e recursos](./10-referencias/01-links.md) | Documentações, artigos, papers e ferramentas referenciados |

---

## Referências principais

Esta documentação foi construída a partir das seguintes fontes de autoridade:

- **LlamaIndex Docs** — arquitetura de RAG e técnicas avançadas
- **LangChain Tutorials** — LCEL, retrievers e roteamento
- **Pinecone Learning Center** — embeddings, chunking e busca semântica
- **Supabase Vector (pgvector)** — RAG com controle de acesso e RLS
- **Dify.ai** — orquestração visual e low-code
- **OpenAI Platform Guides** — embeddings e modelos de linguagem

---

> Documentação mantida como Markdown estático. Renderiza corretamente no GitHub, GitLab e qualquer visualizador Markdown que suporte tabelas e Mermaid.
