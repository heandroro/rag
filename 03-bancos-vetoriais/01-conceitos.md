# Conceitos de Bancos Vetoriais

> O que são, como funcionam internamente e os conceitos fundamentais que todo desenvolvedor de RAG precisa conhecer.

---

## O que é um banco vetorial

Um banco vetorial (vector store ou vector database) é um sistema de armazenamento especializado em:
1. Guardar vetores de alta dimensão junto com seus metadados
2. Responder eficientemente à pergunta: **"quais vetores são mais próximos deste vetor de query?"**

Essa segunda operação é chamada de **Approximate Nearest Neighbor search (ANN)**.

---

## ANN — Approximate Nearest Neighbor

Buscar os `k` vetores mais próximos em um espaço de 1536 dimensões com 1 milhão de vetores é computacionalmente caro se feito de forma exata (comparar com todos os vetores).

**Busca exata:** $O(n \cdot d)$ — impraticável para bases grandes  
**ANN:** compromisso entre velocidade e precisão — 99% de recall com 10x menos operações

Os bancos vetoriais usam índices ANN para acelerar a busca:

---

## Tipos de índice

### HNSW (Hierarchical Navigable Small World)

O índice mais popular. Constrói um grafo hierárquico onde:
- Camadas superiores: poucos nós, conexões de longo alcance (navegação rápida)
- Camadas inferiores: todos os nós, conexões de curto alcance (precisão)

A busca começa no topo e desce refinando até encontrar os vizinhos mais próximos.

**Características:**
- Excelente recall (>99% tipicamente)
- Baixa latência de query
- Alto uso de memória (grafo armazenado em RAM)
- Inserção incremental eficiente

**Usado em:** Qdrant, Weaviate, pgvector (padrão), Chroma

**Parâmetros importantes:**
- `ef_construction` — qualidade do índice na construção (mais alto = mais lento para indexar, mas melhor recall)
- `m` — número de conexões por nó (mais alto = mais memória, melhor recall)

---

### IVF (Inverted File Index)

Divide o espaço vetorial em clusters (células Voronoi). Na busca, examina apenas os clusters mais próximos do vetor de query.

**Características:**
- Menor uso de memória que HNSW
- Latência um pouco maior
- Precisa ser construído sobre um dataset inicial (não funciona bem com poucos dados)
- Boa escalabilidade para bases muito grandes

**Usado em:** FAISS (com vários subtipos: IVF, IVFFlat, IVFPQ)

**Parâmetros importantes:**
- `nlist` — número de clusters (mais clusters = mais precisão, mais memória)
- `nprobe` — quantos clusters examinar na query (mais = mais lento, mais preciso)

---

### Flat (Busca exata)

Compara o vetor de query com todos os vetores armazenados. Sem aproximação.

**Características:**
- 100% de recall sempre
- Lento para bases grandes
- Sem parâmetros de qualidade para ajustar

**Quando usar:** bases pequenas (< 50k vetores), quando recall 100% é obrigatório

---

## Quantização de vetores

Para economizar memória, os bancos vetoriais suportam quantização:

**Float32 (padrão):** 4 bytes por dimensão  
**Float16:** 2 bytes — metade da memória, levíssima perda de precisão  
**Int8 (scalar quantization):** 1 byte — 4x menos memória, ~1% de perda de recall  
**Binary:** 1 bit — 32x menos memória, usado para very large scale

```
1M vetores × 1536 dims:
Float32: 6 GB
Float16: 3 GB
Int8:    1.5 GB
Binary:  192 MB
```

Qdrant e pgvector suportam quantização configurável.

---

## Namespaces e coleções

Separação lógica dentro do mesmo banco vetorial:

- **Pinecone:** namespaces dentro de um índice
- **Qdrant:** coleções separadas por tipo de dado
- **ChromaDB:** coleções
- **pgvector:** tabelas separadas no PostgreSQL

**Quando usar namespaces/coleções:**
- Separar dados de diferentes clientes (multi-tenancy)
- Separar documentos de diferentes domínios
- A/B testing de diferentes configurações de embedding

---

## Filtros por metadados

Todos os bancos modernos suportam filtros combinados com a busca vetorial:

```python
# Busca vetorial + filtro por metadados
results = store.similarity_search(
    query_vector=query_emb,
    top_k=10,
    filter={
        "department": "juridico",
        "year": {"$gte": 2023},
        "status": "ativo"
    }
)
```

**Importante:** o filtro é aplicado *antes ou durante* a busca vetorial (pre-filtering), não depois. Isso garante que o top-k retornado respeite o filtro.

Implementações:
- **Qdrant:** filtros nativos muito flexíveis (full JSON filter)
- **pgvector:** WHERE clause normal do PostgreSQL
- **Pinecone:** metadata filter via API
- **Chroma:** `where` dict

---

## Upsert vs. Insert

**Upsert** (update + insert) é a operação padrão: se o ID já existe, atualiza; se não existe, cria. Isso é importante para reindexar documentos atualizados sem duplicatas.

```python
# Padrão para ingestão idempotente
store.upsert(
    id=f"doc_{hash(chunk_text)}",
    vector=embedding,
    metadata={"text": chunk_text, "source": "manual.pdf"}
)
```

---

## Leitura seguinte

- [02 Comparativo de bancos vetoriais](./02-comparativo.md)
- [03 Quando usar cada um](./03-quando-usar-cada-um.md)
