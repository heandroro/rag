# Anatomia do Pipeline RAG

> Walkthrough detalhado de cada etapa do pipeline, com as decisões técnicas relevantes em cada passo.

---

## Diagrama completo

```mermaid
flowchart TD
    subgraph OFFLINE["FASE OFFLINE — Ingestão"]
        A[Documentos brutos\nPDF, DOCX, HTML, DB] --> B[Carregamento\nDocument Loaders]
        B --> C[Limpeza e normalização]
        C --> D[Chunking\nEscolha da estratégia]
        D --> E[Geração de Embeddings\nModelo de embedding]
        E --> F[(Banco Vetorial\nVector Store)]
    end

    subgraph ONLINE["FASE ONLINE — Query"]
        G[Query do usuário] --> H[Embed da query\nMesmo modelo]
        H --> I[Similarity Search\ntop-k chunks]
        F -->|vetores| I
        I --> J{Reranking?\nOpcional}
        J -->|sim| K[Cross-encoder\nreordena chunks]
        J -->|não| L[Chunks selecionados]
        K --> L
        L --> M[Montagem do prompt\nAugmentation]
        G -->|pergunta original| M
        M --> N[LLM\nGeneration]
        N --> O[Resposta fundamentada\n+ fontes opcionais]
    end
```

---

## Fase 1 — Carregamento (Document Loading)

O primeiro passo é transformar documentos em texto puro processável.

**Tipos de fonte e ferramentas:**

| Tipo de fonte | Ferramentas |
|---|---|
| PDF | `pypdf`, `pdfplumber`, `pymupdf` (Fitz), `unstructured` |
| DOCX / Office | `python-docx`, `unstructured` |
| HTML / web | `BeautifulSoup`, `trafilatura`, `playwright` |
| Markdown | leitura direta com splitting por headers |
| Bancos de dados | SQLAlchemy + query → texto |
| APIs | Requisição HTTP → JSON → serialização em texto |
| Código-fonte | Linguagem específica + comentários |

**Decisão importante:** usar `unstructured` unifica o carregamento de múltiplos formatos, mas adiciona dependências pesadas. Para PDFs simples, `pypdf` é suficiente.

**O que fazer durante o carregamento:**
- Remover cabeçalhos, rodapés e números de página repetidos
- Normalizar encoding (UTF-8)
- Extrair metadados relevantes (título, data, autor, URL de origem) — esses metadados são armazenados junto com os chunks e usados em filtros

---

## Fase 2 — Chunking

Dividir o documento em fragmentos menores otimizados para embedding e retrieval.

**Parâmetros principais:**
- `chunk_size` — número de tokens ou caracteres por chunk (ex.: 512 tokens)
- `chunk_overlap` — sobreposição entre chunks consecutivos para preservar contexto de fronteira (ex.: 50 tokens)

**Estratégias disponíveis:** ver detalhes em [02 Estratégias de chunking](../02-chunking/02-estrategias.md)

**Regra prática:**
```
chunk pequeno (128–256 tokens)  → maior precisão, menor contexto por chunk
chunk médio (512–1024 tokens)   → equilíbrio (recomendado como ponto de partida)
chunk grande (1024–2048 tokens) → mais contexto, retrieval menos preciso
```

**Metadados por chunk:** cada chunk deve carregar ao menos:
- `source` — arquivo ou URL de origem
- `chunk_index` — posição no documento
- `doc_title` — título do documento pai
- Qualquer outro campo relevante para filtros (departamento, data, categoria)

---

## Fase 3 — Geração de Embeddings

Transforma cada chunk de texto em um vetor numérico de dimensão fixa.

```python
# Exemplo de referência (OpenAI)
from openai import OpenAI
client = OpenAI()

response = client.embeddings.create(
    input="Texto do chunk aqui",
    model="text-embedding-3-small"
)
vector = response.data[0].embedding  # lista de 1536 floats
```

**Regra crítica:** o modelo de embedding usado na ingestão e na query **deve ser o mesmo**. Trocar o modelo exige reindexar toda a base.

**Dimensões comuns:**
- `text-embedding-3-small` (OpenAI) → 1536 dims (ou 512 com `dimensions` param)
- `text-embedding-3-large` (OpenAI) → 3072 dims
- `bge-m3` (BAAI) → 1024 dims, multilingual
- `nomic-embed-text` (Nomic / Ollama) → 768 dims, local

---

## Fase 4 — Armazenamento no Banco Vetorial

Os vetores (e os metadados + texto original) são armazenados para consulta rápida.

**O que é armazenado:**
```
{
  "id": "doc_123_chunk_5",
  "vector": [0.021, -0.134, 0.887, ...],  // 1536 floats
  "text": "O prazo para recurso é de 15 dias...",
  "metadata": {
    "source": "manual_rh_v3.pdf",
    "page": 42,
    "department": "rh",
    "created_at": "2024-11-01"
  }
}
```

**Estruturas de índice:** os bancos vetoriais usam índices ANN (Approximate Nearest Neighbor) para buscas rápidas mesmo com milhões de vetores:
- **HNSW** (Hierarchical Navigable Small World) — padrão em Qdrant, Weaviate, pgvector
- **IVF** (Inverted File Index) — usado no FAISS, boa para escala muito grande
- **Flat** — busca exata, lenta para bases grandes, boa para < 50k vetores

---

## Fase 5 — Query: Embed da pergunta

Quando o usuário faz uma pergunta, ela é convertida para vetor usando o **mesmo modelo de embedding**.

```python
query = "Qual é o prazo para entrar com recurso?"
query_vector = embed(query)  # mesmo modelo da ingestão
```

---

## Fase 6 — Similarity Search (top-k)

O banco vetorial compara o vetor da query contra todos os vetores armazenados e retorna os `k` mais próximos.

**Métricas de similaridade:**
- **Cosine similarity** — padrão, mede ângulo entre vetores, independente da magnitude
- **Dot product** — mais rápida, funciona bem com vetores normalizados
- **L2 (distância euclidiana)** — usada em casos específicos

**top-k típico:** retornar entre 5 e 20 chunks para reranking posterior. Recuperar poucos demais arrisca perder informação relevante; muitos demais polui o contexto do LLM.

**Filtros por metadados:** a maioria dos bancos vetoriais suporta filtros combinados com a busca vetorial:
```python
# Busca vetorial filtrada por departamento
results = store.similarity_search(
    query_vector,
    top_k=10,
    filter={"department": "rh", "created_at": {"$gte": "2024-01-01"}}
)
```

---

## Fase 7 — Reranking (opcional mas recomendado)

Os `top-k` chunks recuperados por similaridade são reordenados por um modelo mais preciso (cross-encoder).

**Por que rerankar:** a busca vetorial usa bi-encoders (query e documento encodados separadamente). Cross-encoders processam a query e o documento juntos, capturando interações mais finas.

```
Resultado sem reranking:  chunk_3 > chunk_7 > chunk_1 > chunk_9 > chunk_2
Resultado com reranking:  chunk_7 > chunk_1 > chunk_3 > chunk_2 > chunk_9
```

Após reranking, seleciona-se apenas os top 3–5 chunks para o contexto do LLM.

---

## Fase 8 — Montagem do Prompt (Augmentation)

Os chunks selecionados são inseridos no prompt junto com a pergunta original.

**Template base:**
```
Você é um assistente especializado em {domínio}.
Responda à PERGUNTA usando apenas o CONTEXTO fornecido.
Se o contexto não contiver a informação, diga explicitamente que não sabe.
Não invente informações além do que está no contexto.

PERGUNTA:
{pergunta do usuário}

CONTEXTO:
[Fonte: {source_1}]
{chunk_1}

[Fonte: {source_2}]
{chunk_2}

[Fonte: {source_3}]
{chunk_3}

RESPOSTA:
```

**Decisões no template:**
- Incluir ou não a instrução de citar fontes
- Tom e nível de formalidade
- Idioma de resposta (forçar PT-BR se necessário)
- Formato da resposta (texto corrido, bullet points, tabela)

---

## Fase 9 — Geração (Generation)

O LLM recebe o prompt aumentado e gera a resposta.

**Parâmetros relevantes:**
- `temperature` — 0.0 para respostas factuais determinísticas; 0.3–0.7 para conteúdo criativo
- `max_tokens` — limitar o tamanho da resposta para controle de custo
- `stream=True` — streaming para UX responsiva

**Retorno recomendado:**
```python
{
  "answer": "O prazo para recurso é de 15 dias úteis...",
  "sources": [
    {"source": "manual_rh_v3.pdf", "page": 42, "chunk": "...trecho..."},
    {"source": "politica_disciplinar.pdf", "page": 7, "chunk": "...trecho..."}
  ],
  "confidence": "high"  # derivado do score de reranking
}
```

---

## Checklist de qualidade do pipeline

Antes de colocar em produção, valide cada etapa:

- [ ] Loaders extraem texto limpo (sem artefatos de PDF, encoding correto)
- [ ] Chunks fazem sentido lidos de forma isolada (um humano entende sem contexto?)
- [ ] Metadados relevantes estão presentes em cada chunk
- [ ] O mesmo modelo de embedding é usado na ingestão e na query
- [ ] top-k configurado para recuperar mais chunks do que serão usados (margem para reranking)
- [ ] Prompt instrui o LLM a não alucinar além do contexto
- [ ] Fontes são retornadas junto com a resposta

---

## Leitura seguinte

- [04 Árvore de decisão](./04-arvore-de-decisao.md)
- [01 O que são embeddings](../01-embeddings/01-o-que-sao-embeddings.md)
- [02 Estratégias de chunking](../02-chunking/02-estrategias.md)
