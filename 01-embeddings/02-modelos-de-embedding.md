# Modelos de Embedding

> Guia prático para escolher o modelo de embedding certo para o seu caso de uso.

---

## Famílias de modelos

### OpenAI — text-embedding-3

Os modelos oficiais da OpenAI. São a escolha padrão quando já se usa o ecossistema OpenAI.

**text-embedding-3-small**
- Dimensão: 1536 (reduzível via parâmetro `dimensions`)
- Tokens máximos: 8.191
- Custo (2025): ~$0.02 / 1M tokens
- Uso: recomendado para a maioria dos casos de produção — bom equilíbrio custo/qualidade
- Suporta `dimensions` param para reduzir para 512 ou 256 (menos custo de armazenamento com pouca perda de qualidade)

**text-embedding-3-large**
- Dimensão: 3072
- Tokens máximos: 8.191
- Custo (2025): ~$0.13 / 1M tokens
- Uso: quando qualidade máxima é prioritária e custo é secundário

```python
# Snippet de referência
from openai import OpenAI
client = OpenAI()

# Embedding com dimensão reduzida
response = client.embeddings.create(
    model="text-embedding-3-small",
    input="texto do chunk ou da query",
    dimensions=512  # opcional — reduz o vetor sem retreinar
)
vector = response.data[0].embedding
```

---

### BAAI — BGE (Beijing Academy of AI)

Família open-source de alto desempenho, especialmente em multilíngue. Pode ser rodada localmente.

**bge-m3**
- Dimensão: 1024
- Tokens máximos: 8.192
- Multilíngue: sim (mais de 100 idiomas, excelente PT-BR)
- Hospedagem: local via `FlagEmbedding` ou HuggingFace `transformers`
- Diferencial: suporta *dense*, *sparse* e *colbert* retrieval no mesmo modelo

**bge-large-en-v1.5** / **bge-base-en-v1.5**
- Foco em inglês
- Boa performance em benchmarks BEIR
- Não recomendado para bases em PT-BR

```python
# Snippet de referência — bge-m3 local
from FlagEmbedding import BGEM3FlagModel

model = BGEM3FlagModel("BAAI/bge-m3", use_fp16=True)

embeddings = model.encode(
    ["texto 1", "texto 2"],
    batch_size=12,
    max_length=512
)["dense_vecs"]
```

---

### Microsoft — E5

Família de modelos com bom suporte multilíngue.

**multilingual-e5-large**
- Dimensão: 1024
- Tokens máximos: 514
- Multilíngue: sim
- Hospedagem: local via SentenceTransformers ou HuggingFace

**e5-mistral-7b-instruct**
- Dimensão: 4096
- Contexto: 32.768 tokens
- Modelo grande baseado em Mistral — alta qualidade, alto custo de CPU/GPU

```python
# Snippet de referência — E5 via SentenceTransformers
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("intfloat/multilingual-e5-large")

# IMPORTANTE: prefixo obrigatório para E5
query = "query: Qual é a política de férias?"
docs  = ["passage: Os funcionários têm direito a 30 dias..."]

q_emb = model.encode(query)
d_emb = model.encode(docs)
```

---

### Nomic — nomic-embed-text

Modelo open-source com boa performance e licença comercial permissiva.

**nomic-embed-text-v1.5**
- Dimensão: 768
- Tokens máximos: 8.192
- Multilíngue: limitado (principalmente inglês)
- Diferencial: suporta Matryoshka embeddings (dimensão reduzível)
- Disponível via Ollama — ideal para ambiente local

```python
# Snippet de referência — via Ollama
import ollama

response = ollama.embeddings(
    model="nomic-embed-text",
    prompt="texto do chunk"
)
vector = response["embedding"]
```

---

### Modelos via Ollama (totalmente local)

O Ollama permite rodar modelos de embedding localmente sem nenhuma API externa. Ideal para dados sensíveis.

Modelos disponíveis:
- `nomic-embed-text` — mais popular, 768 dims
- `mxbai-embed-large` — 1024 dims, boa qualidade
- `all-minilm` — 384 dims, muito leve, limitado em PT-BR
- `bge-m3` — 1024 dims, multilíngue (puxar via Ollama)

```bash
# Instalar modelo
ollama pull nomic-embed-text
ollama pull mxbai-embed-large
```

---

### Modelos de Reranking

Além dos modelos de embedding (bi-encoders), existem modelos especializados em reranking (cross-encoders):

**ms-marco-MiniLM-L-6-v2** (MS Marco)
- Leve, rápido
- Treinado para relevância em inglês

**bge-reranker-large** (BAAI)
- Boa qualidade multilíngue
- Mais pesado que o MiniLM

**Cohere Rerank API**
- Serviço gerenciado
- Excelente qualidade, suporta PT-BR
- Custo por query

```python
# Snippet de referência — reranking com SentenceTransformers
from sentence_transformers import CrossEncoder

reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

pairs = [
    ("Qual é o prazo para recurso?", chunk_1_text),
    ("Qual é o prazo para recurso?", chunk_2_text),
    ("Qual é o prazo para recurso?", chunk_3_text),
]

scores = reranker.predict(pairs)
ranked = sorted(zip(scores, chunks), reverse=True)
```

---

## Como trocar de modelo sem reindexar (não é possível)

**Importante:** você **não pode** trocar o modelo de embedding sem reprocessar toda a base. Os vetores armazenados são específicos para o modelo que os gerou.

Estratégia para migração:
1. Gerar novos embeddings com o novo modelo em paralelo (novo índice ou namespace)
2. Rodar avaliação A/B comparando qualidade dos dois
3. Redirecionar o tráfego para o novo índice
4. Deletar o índice antigo

---

## Leitura seguinte

- [03 Comparativo de modelos](./03-comparativo-modelos.md)
- [01 Por que chunking](../02-chunking/01-por-que-chunking.md)
