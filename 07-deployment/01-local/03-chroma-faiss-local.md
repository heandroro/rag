# Chroma e FAISS Local

> Bancos vetoriais que rodam inteiramente em processo — sem servidor separado, ideais para desenvolvimento e aplicações single-process.

---

## Chroma — vetorial persistido em arquivo

Chroma é o vector store padrão para desenvolvimento local. Persiste os dados em disco e não requer servidor externo.

### Instalação

```bash
pip install chromadb langchain-chroma
```

### Uso básico

```python
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

# Criar ou carregar collection persistida
vectorstore = Chroma(
    collection_name="minha_base",
    embedding_function=embeddings,
    persist_directory="./storage/chroma"   # persiste automaticamente
)

# Adicionar documentos
vectorstore.add_documents(chunks)

# Buscar
docs = vectorstore.similarity_search("minha query", k=5)

# Com scores de similaridade
docs_with_scores = vectorstore.similarity_search_with_score("minha query", k=5)
for doc, score in docs_with_scores:
    print(f"Score: {score:.3f} | {doc.page_content[:100]}")
```

### Filtros por metadados

```python
from langchain_core.documents import Document

# Adicionar com metadados
chunks_com_meta = [
    Document(
        page_content="Conteúdo do chunk...",
        metadata={"source": "contrato.pdf", "page": 3, "category": "juridico"}
    )
]
vectorstore.add_documents(chunks_com_meta)

# Buscar apenas de uma categoria
docs = vectorstore.similarity_search(
    "prazo de entrega",
    k=5,
    filter={"category": "juridico"}   # filtro no Chroma usa dict
)
```

### Limitações do Chroma local

- **Single-process:** múltiplos processos não podem acessar o mesmo `persist_directory` simultaneamente
- **Sem concorrência:** não é adequado para APIs com múltiplos workers (use `--workers 1` com Uvicorn, ou migre para Qdrant)
- **Tamanho:** funciona bem até ~1M chunks; acima disso, considere Qdrant ou pgvector

---

## FAISS — busca vetorial em memória

FAISS (Facebook AI Similarity Search) carrega tudo em RAM — extremamente rápido, mas sem persistência nativa fácil de usar.

### Instalação

```bash
# CPU
pip install faiss-cpu

# GPU (NVIDIA)
pip install faiss-gpu
```

### Uso básico com LangChain

```python
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings

embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

# Criar index FAISS a partir de documentos
vectorstore = FAISS.from_documents(chunks, embeddings)

# Buscar
docs = vectorstore.similarity_search("minha query", k=5)
```

### Persistência manual com FAISS

```python
import os

# Salvar
vectorstore.save_local("storage/faiss_index")

# Carregar
if os.path.exists("storage/faiss_index"):
    vectorstore = FAISS.load_local(
        "storage/faiss_index",
        embeddings,
        allow_dangerous_deserialization=True  # requerido explicitamente
    )
```

### FAISS com índices diferentes

```python
import faiss
import numpy as np

dimension = 1536  # dimensão do embedding (text-embedding-3-small)

# Flat (busca exata — mais preciso, mais lento para grandes bases)
index_flat = faiss.IndexFlatL2(dimension)

# IVF (busca aproximada — muito mais rápido para bases grandes)
quantizer = faiss.IndexFlatL2(dimension)
index_ivf = faiss.IndexIVFFlat(quantizer, dimension, 100)  # 100 clusters
index_ivf.train(np.array(embeddings_array))  # precisa de treino

# HNSW (equilíbrio velocidade/precisão — recomendado para produção local)
index_hnsw = faiss.IndexHNSWFlat(dimension, 32)  # 32 = M parameter
```

---

## Quando usar Chroma vs. FAISS

| Critério | Chroma | FAISS |
|---|---|---|
| **Persistência** | ✅ Nativa e automática | ⚠️ Manual (save/load) |
| **Metadados + filtros** | ✅ Nativo | ⚠️ Requer código extra |
| **Velocidade de busca** | ✅ Boa | ✅ Excelente (RAM) |
| **Multi-process** | ❌ Single-process | ✅ Carrega por processo |
| **Facilidade de uso** | ✅ Alto nível | ⚠️ Mais baixo nível |
| **Base muito grande** | ⚠️ Limites em +1M docs | ✅ Escala bem |
| **Ideal para** | Prototipação, MVP rápido | Análise offline, batchs |

---

## Migrando de Chroma para Qdrant

Quando o projeto crescer além do single-process, Qdrant é o próximo passo natural — mesma API, mais funcionalidades:

```python
# Antes (Chroma)
from langchain_chroma import Chroma
vectorstore = Chroma(persist_directory="./storage/chroma", ...)

# Depois (Qdrant — troca quase que drop-in)
from langchain_qdrant import Qdrant
from qdrant_client import QdrantClient

client = QdrantClient(url="http://localhost:6333")
vectorstore = Qdrant(client=client, collection_name="base", embeddings=embeddings)
```

---

## Leitura seguinte

- [Docker Compose com Qdrant e pgvector](../02-docker/02-qdrant-pgvector.md)
- [VPS com Nginx e systemd](../03-vps-servidor-proprio/01-gunicorn-nginx.md)
