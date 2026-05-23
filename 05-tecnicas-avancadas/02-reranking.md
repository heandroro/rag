# Reranking

> Reordenar os chunks recuperados usando um modelo mais preciso antes de enviar ao LLM.

---

## Por que reranking importa

A busca vetorial usa **bi-encoders**: a query e os documentos são encodados separadamente. Isso é eficiente (embeddings de documentos são pré-computados), mas perde nuances de relevância.

**Cross-encoders** processam a query e o documento juntos em um único forward pass — capturando interações finas entre os termos. São mais lentos, mas muito mais precisos.

```
Busca vetorial (bi-encoder):
  embed(query) → vetor_q
  embed(doc_i) → vetor_i  (pré-computado)
  score = cosine(vetor_q, vetor_i)

Reranking (cross-encoder):
  cross_encoder(query, doc_i) → score_relevância  (mais preciso)
```

**Pipeline típico:**
1. Busca vetorial recupera top-20 chunks (recall alto, precisão moderada)
2. Cross-encoder reordena os 20 por relevância real
3. LLM recebe apenas os top-3 ou top-5 (contexto enxuto e preciso)

---

## Modelos de reranking

### ms-marco-MiniLM (local, leve)

```python
from sentence_transformers import CrossEncoder

reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

query = "Qual é o prazo para recurso?"
chunks = ["chunk 1 texto...", "chunk 2 texto...", "chunk 3 texto..."]

pairs = [(query, chunk) for chunk in chunks]
scores = reranker.predict(pairs)

# Ordenar do maior para o menor score
ranked = sorted(zip(scores, chunks), key=lambda x: x[0], reverse=True)
top_chunks = [chunk for _, chunk in ranked[:3]]
```

### bge-reranker (multilíngue, melhor para PT-BR)

```python
from sentence_transformers import CrossEncoder

# bge-reranker-v2-m3: multilíngue, excelente qualidade
reranker = CrossEncoder("BAAI/bge-reranker-v2-m3")

scores = reranker.predict(pairs)
```

### Cohere Rerank API (gerenciado, alta qualidade)

```python
import cohere

co = cohere.Client("COHERE_API_KEY")

results = co.rerank(
    query="Qual é o prazo para recurso?",
    documents=chunks,
    model="rerank-multilingual-v3.0",
    top_n=3
)

top_chunks = [result.document["text"] for result in results.results]
```

---

## Integração com LangChain

```python
from langchain.retrievers import ContextualCompressionRetriever
from langchain.retrievers.document_compressors import CrossEncoderReranker
from langchain_community.cross_encoders import HuggingFaceCrossEncoder

# Modelo de reranking
model = HuggingFaceCrossEncoder(model_name="BAAI/bge-reranker-v2-m3")
compressor = CrossEncoderReranker(model=model, top_n=3)

# Retriever base (busca vetorial) + compressor (reranking)
compression_retriever = ContextualCompressionRetriever(
    base_compressor=compressor,
    base_retriever=vectorstore.as_retriever(search_kwargs={"k": 15})
)

# Uso normal — reranking é transparente
docs = compression_retriever.invoke("Qual é o prazo para recurso?")
```

---

## Integração com LlamaIndex

```python
from llama_index.core.postprocessor.cohere_rerank import CohereRerank
from llama_index.postprocessor.sentence_transformer_rerank import SentenceTransformerRerank

# Cohere (gerenciado)
reranker = CohereRerank(api_key="COHERE_API_KEY", top_n=3)

# Local com SentenceTransformers
reranker = SentenceTransformerRerank(
    model="BAAI/bge-reranker-v2-m3",
    top_n=3
)

query_engine = index.as_query_engine(
    similarity_top_k=15,      # recupera 15, rerank retorna 3
    node_postprocessors=[reranker]
)
```

---

## Quando o reranking não é necessário

- Base de conhecimento muito pequena (< 1.000 chunks) onde a busca vetorial já é precisa
- Casos onde latência é crítica e custo de reranking é inaceitável
- Quando o embedding model já é um reranker implícito (modelos como ColBERT)

---

## Impacto no desempenho

| Configuração | Recall@5 | Latência |
|---|---|---|
| Busca vetorial pura (top-5) | ~85% | 50ms |
| Busca vetorial top-20 + reranking → top-5 | ~95% | 150–300ms |
| Hybrid search top-20 + reranking → top-5 | ~97% | 200–400ms |

Valores aproximados — variam com modelo, hardware e domínio.

---

## Leitura seguinte

- [03 Query Routing](./03-query-routing.md)
- [04 Multi-Query Retriever](./04-multi-query.md)
