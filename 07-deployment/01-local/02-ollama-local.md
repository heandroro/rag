# Ollama Local — LLMs sem API externa

> Rodar modelos de linguagem (LLM + embedding) inteiramente na máquina local, sem custo de API e sem enviar dados para fora.

---

## O que é Ollama

Ollama é um runtime local para modelos open-source (LLaMA, Mistral, Gemma, Qwen, nomic-embed, etc.). Expõe uma API REST compatível com o formato OpenAI, facilitando integração com LangChain/LlamaIndex.

---

## Instalação

```bash
# macOS
brew install ollama

# Linux
curl -fsSL https://ollama.com/install.sh | sh

# Windows: baixar instalador em https://ollama.com/download
```

---

## Rodando modelos

```bash
# Iniciar o servidor Ollama (fica em background)
ollama serve

# Em outro terminal: baixar e rodar um modelo
ollama pull llama3.2          # modelo de geração (~2GB)
ollama pull nomic-embed-text  # modelo de embedding (~274MB)

# Testar diretamente no terminal
ollama run llama3.2 "O que é RAG?"

# Listar modelos disponíveis localmente
ollama list
```

---

## Modelos recomendados para RAG

| Uso | Modelo | Tamanho | VRAM necessária |
|---|---|---|---|
| **Geração (qualidade)** | llama3.1:8b | ~4.7GB | 8GB |
| **Geração (rápido)** | llama3.2:3b | ~2GB | 4GB |
| **Geração (PT-BR)** | qwen2.5:7b | ~4.4GB | 8GB |
| **Geração (sem GPU)** | llama3.2:1b | ~1.3GB | CPU OK |
| **Embedding** | nomic-embed-text | ~274MB | CPU OK |
| **Embedding (multilíngue)** | mxbai-embed-large | ~670MB | CPU OK |

> Sem GPU: modelos ≤ 3B são usáveis em CPU, mas lentos. Com GPU (CUDA/Metal): qualquer modelo da lista.

---

## Integração com LangChain

```python
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

# LLM local
llm = ChatOllama(
    model="llama3.2",
    temperature=0,
    base_url="http://localhost:11434"  # padrão do Ollama
)

# Embeddings locais
embeddings = OllamaEmbeddings(
    model="nomic-embed-text",
    base_url="http://localhost:11434"
)

# Vectorstore com embeddings locais
vectorstore = Chroma.from_documents(
    documents=chunks,
    embedding=embeddings,
    persist_directory="storage/chroma_ollama"
)

retriever = vectorstore.as_retriever(search_kwargs={"k": 5})

prompt = ChatPromptTemplate.from_template("""
Responda à pergunta usando apenas o contexto abaixo.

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

answer = chain.invoke("Qual é o prazo para recurso?")
```

---

## Integração com LlamaIndex

```python
from llama_index.llms.ollama import Ollama
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.core import Settings, VectorStoreIndex

# Configurar Settings globais
Settings.llm = Ollama(model="llama3.2", request_timeout=120.0)
Settings.embed_model = OllamaEmbedding(model_name="nomic-embed-text")

# O resto do pipeline funciona igual
index = VectorStoreIndex.from_documents(docs)
query_engine = index.as_query_engine()
response = query_engine.query("Qual é o prazo para recurso?")
```

---

## Ollama em Docker

```yaml
# docker-compose.yml
services:
  ollama:
    image: ollama/ollama
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama    # modelos persistidos
    # Para GPU NVIDIA:
    # deploy:
    #   resources:
    #     reservations:
    #       devices:
    #         - driver: nvidia
    #           count: 1
    #           capabilities: [gpu]

volumes:
  ollama_data:
```

```bash
# Baixar modelo dentro do container
docker exec ollama ollama pull llama3.2
docker exec ollama ollama pull nomic-embed-text
```

---

## Considerações de desempenho

**Com GPU (recomendado):**
- Mac com Apple Silicon (M1/M2/M3): Metal suportado nativamente — excelente desempenho
- NVIDIA (Linux): CUDA suportado — instalar drivers NVIDIA antes do Ollama
- Intel Arc / AMD: suporte parcial, verificar documentação do Ollama

**Sem GPU (CPU):**
- Modelos 1B–3B: latência de 5–30s por token — aceitável para dev
- Modelos 7B+: muito lento em CPU — não recomendado para produção

---

## Leitura seguinte

- [03 Chroma e FAISS local](./03-chroma-faiss-local.md)
- [Docker Compose com Ollama](../02-docker/03-ollama-em-container.md)
