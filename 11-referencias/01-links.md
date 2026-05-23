# Referências e Links

> Fontes originais e leituras complementares organizadas por categoria.

---

## Documentação oficial

| Projeto | Documentação | Foco |
|---|---|---|
| **LangChain** | [python.langchain.com](https://python.langchain.com) | Framework Python para pipelines LLM e RAG |
| **LlamaIndex** | [docs.llamaindex.ai](https://docs.llamaindex.ai) | Framework especializado em indexação e RAG |
| **Qdrant** | [qdrant.tech/documentation](https://qdrant.tech/documentation) | Vector database de alta performance |
| **ChromaDB** | [docs.trychroma.com](https://docs.trychroma.com) | Vector database local simples |
| **pgvector** | [github.com/pgvector/pgvector](https://github.com/pgvector/pgvector) | Extensão vetorial para PostgreSQL |
| **Ollama** | [ollama.com](https://ollama.com) | LLMs rodando localmente |
| **OpenAI** | [platform.openai.com/docs](https://platform.openai.com/docs) | API de LLMs e embeddings |
| **RAGAS** | [docs.ragas.io](https://docs.ragas.io) | Framework de avaliação de RAG |

---

## Artigos e guias fundamentais

### Conceitos e arquitetura

- **"Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks"** (Lewis et al., 2020) — o artigo original do RAG
  - [arxiv.org/abs/2005.11401](https://arxiv.org/abs/2005.11401)

- **"Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection"** (Asai et al., 2023)
  - [arxiv.org/abs/2310.11511](https://arxiv.org/abs/2310.11511)

- **"RAPTOR: Recursive Abstractive Processing for Tree-Organized Retrieval"**
  - Chunking hierárquico com sumarização em múltiplos níveis
  - [arxiv.org/abs/2401.18059](https://arxiv.org/abs/2401.18059)

### Embeddings

- **"Text Embeddings Reveal (Almost) As Much As Text"** — avaliação de modelos de embedding
  - [arxiv.org/abs/2310.06816](https://arxiv.org/abs/2310.06816)

- **MTEB Leaderboard** — ranking de modelos de embedding em múltiplos benchmarks
  - [huggingface.co/spaces/mteb/leaderboard](https://huggingface.co/spaces/mteb/leaderboard)

### Chunking

- **"Chunking Strategies for LLM Applications"** — guia prático do Pinecone
  - [pinecone.io/learn/chunking-strategies](https://www.pinecone.io/learn/chunking-strategies/)

### Avaliação

- **"RAGAS: Automated Evaluation of Retrieval Augmented Generation"**
  - [arxiv.org/abs/2309.15217](https://arxiv.org/abs/2309.15217)

---

## Tutoriais e guias práticos

### LangChain

- [RAG com LangChain — tutorial oficial](https://python.langchain.com/docs/tutorials/rag/)
- [Conversational RAG](https://python.langchain.com/docs/tutorials/qa_chat_history/)
- [Agentes com LangChain](https://python.langchain.com/docs/tutorials/agents/)
- [Self-RAG com LangGraph](https://langchain-ai.github.io/langgraph/tutorials/rag/langgraph_self_rag/)

### LlamaIndex

- [RAG básico com LlamaIndex](https://docs.llamaindex.ai/en/stable/getting_started/starter_example/)
- [Advanced RAG — técnicas avançadas](https://docs.llamaindex.ai/en/stable/optimizing/advanced_retrieval/)
- [Building agentic RAG with Llamaindex](https://docs.llamaindex.ai/en/stable/use_cases/agents/)

### Pinecone

- [RAG Explained — série de artigos](https://www.pinecone.io/learn/retrieval-augmented-generation/)
- [Hybrid Search](https://www.pinecone.io/learn/hybrid-search-intro/)
- [Vector Databases Explained](https://www.pinecone.io/learn/vector-database/)

### Supabase

- [pgvector com Supabase — guia](https://supabase.com/docs/guides/ai/vector-columns)
- [Row Level Security para IA](https://supabase.com/docs/guides/ai/rag-with-permissions)

---

## Deployment e infraestrutura

- **FastAPI** — [fastapi.tiangolo.com](https://fastapi.tiangolo.com)
- **Docker Documentation** — [docs.docker.com](https://docs.docker.com)
- **Kubernetes Docs** — [kubernetes.io/docs](https://kubernetes.io/docs)
- **Helm** — [helm.sh/docs](https://helm.sh/docs)
- **Gunicorn** — [docs.gunicorn.org](https://docs.gunicorn.org)

### Cloud

- **AWS Bedrock** — [aws.amazon.com/bedrock](https://aws.amazon.com/bedrock)
- **Google Vertex AI** — [cloud.google.com/vertex-ai](https://cloud.google.com/vertex-ai)
- **Azure OpenAI** — [azure.microsoft.com/products/ai-services/openai-service](https://azure.microsoft.com/products/ai-services/openai-service)

---

## Segurança

- **OWASP LLM Top 10** — riscos específicos de aplicações com LLMs
  - [owasp.org/www-project-top-10-for-large-language-model-applications](https://owasp.org/www-project-top-10-for-large-language-model-applications/)

- **Prompt Injection** — Simon Willison
  - [simonwillison.net/series/prompt-injection/](https://simonwillison.net/series/prompt-injection/)

- **LGPD** — Lei Geral de Proteção de Dados (Brasil)
  - [planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm)

---

## Modelos locais

- **Hugging Face Hub** — [huggingface.co/models](https://huggingface.co/models)
- **GGUF models (llama.cpp)** — [huggingface.co/TheBloke](https://huggingface.co/TheBloke)
- **bge embeddings (BAAI)** — [huggingface.co/BAAI](https://huggingface.co/BAAI)
- **Mistral** — [mistral.ai](https://mistral.ai)
- **Llama 3 (Meta)** — [llama.meta.com](https://llama.meta.com)

---

## Comunidades

- **LangChain Discord** — [discord.gg/langchain](https://discord.gg/langchain)
- **LlamaIndex Discord** — [discord.gg/llamaindex](https://discord.gg/llamaindex)
- **r/LocalLLaMA** — [reddit.com/r/LocalLLaMA](https://reddit.com/r/LocalLLaMA)
- **Hugging Face Forum** — [discuss.huggingface.co](https://discuss.huggingface.co)

---

## Voltar ao índice

- [README — índice completo](../README.md)
