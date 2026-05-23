# Quando Usar Cada Banco Vetorial

> Guia de decisão prático por cenário de uso e contexto de infraestrutura.

---

## Por cenário de uso

### Prototipação e desenvolvimento local

**Use: ChromaDB (persistente em disco)**

- Setup: `pip install chromadb` — sem Docker, sem servidor
- Dados sobrevivem ao restart (modo `PersistentClient`)
- Integração direta com LangChain e LlamaIndex (um liner)
- Limitação: não escala para produção com milhões de vetores

**Alternativa para zero dependências:** FAISS in-memory — mas perde dados no restart

---

### Já tenho PostgreSQL em produção

**Use: pgvector**

- Adicionar `CREATE EXTENSION vector;` é suficiente
- Seus dados ficam no mesmo banco que já existe (backups, replicação, monitoramento incluídos)
- RLS nativa do Postgres (controle de acesso por usuário) — ver [01 RLS com pgvector](../08-seguranca/01-rls-pgvector.md)
- Não precisa aprender nova ferramenta ou manter nova infraestrutura

**Quando NÃO usar pgvector:**
- Base com mais de 1 milhão de vetores onde latência de busca é crítica (< 10ms)
- Escala horizontal de queries de busca vetorial (pgvector não distribui buscas)

---

### Produto SaaS, zero ops, escala variável

**Use: Pinecone Serverless**

- Cobra apenas pelo que usa (storage + queries)
- Zero servidores para gerenciar
- Funciona bem com OpenAI e LangChain out-of-the-box

**Alternativa gerenciada open-source:** Qdrant Cloud — mesmo modelo SaaS mas open-source

---

### Dados sensíveis, não podem sair da infraestrutura

**Use: Qdrant (Docker) ou pgvector (auto-hospedado)**

- Qdrant: performance excelente, filtros avançados, deploy simples via Docker
- pgvector: se já tem Postgres na infra — solução mais simples

**Não use:** Pinecone, Weaviate Cloud, ChromaDB com servidor remoto — todos enviam dados para fora

---

### Multi-tenant (dados de múltiplos clientes no mesmo sistema)

**Use: pgvector com RLS, ou Qdrant com payload filter**

**pgvector + RLS:**
```sql
-- Cada tenant só vê seus próprios vetores
ALTER TABLE document_chunks ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON document_chunks
    FOR ALL TO authenticated
    USING (tenant_id = current_setting('app.current_tenant_id')::bigint);
```

**Qdrant + namespaces:**
```python
# Coleção por tenant, ou payload filter
results = client.search(
    collection_name="all_documents",
    query_vector=query_emb,
    query_filter={"must": [{"key": "tenant_id", "match": {"value": tenant_id}}]},
    limit=5
)
```

---

### Busca híbrida (semântica + lexical/keyword)

**Use: Qdrant, Weaviate ou Pinecone (sparse + dense)**

Se usuários usam termos técnicos específicos, siglas, nomes de produtos ou IDs, a busca vetorial pura pode falhar. Hybrid search resolve isso.

- **Qdrant:** suporta sparse vectors nativamente (SPLADE ou BM25)
- **Weaviate:** BM25 nativo + alpha parameter para mixing
- **Pinecone:** índice híbrido com sparse-dense

Para pgvector, hybrid search requer combinação com `pg_trgm` ou `ts_vector` (busca full-text do Postgres) — mais complexo.

---

### Escala muito alta (> 10M vetores)

**Use: Pinecone, Qdrant Cloud com sharding, ou Weaviate com replication**

Nesta escala, o HNSW ocupa muita RAM. Considere:
- Quantização int8 para reduzir memória
- Sharding por namespace/coleção
- Pinecone Serverless — escala transparente

**Não use:** ChromaDB, FAISS sem customização, pgvector sem read replicas

---

### Pesquisa e experimentação acadêmica

**Use: FAISS**

- Máxima performance para benchmarks
- Suporte a GPU (cuFAISS)
- Controle fino sobre tipo de índice (IVF, PQ, HNSW)
- Sem overhead de servidor

---

## Tabela de decisão rápida

| Situação | Banco recomendado |
|---|---|
| Começando do zero, protótipo | ChromaDB |
| Já tem Postgres | pgvector |
| Produção managed, dados não sensíveis | Pinecone Serverless |
| Produção self-hosted, dados sensíveis | Qdrant (Docker) |
| Multi-tenant com RLS | pgvector + RLS |
| Busca híbrida | Qdrant ou Weaviate |
| > 10M vetores | Pinecone ou Qdrant Cloud |
| Pesquisa / benchmark | FAISS |
| Multimodal (texto + imagem) | Weaviate |

---

## Leitura seguinte

- [01 LlamaIndex](../04-frameworks/01-llamaindex.md)
- [02 Docker Compose básico](../07-deployment/02-docker/01-docker-compose-basico.md)
- [02 Qdrant e pgvector no Docker](../07-deployment/02-docker/02-qdrant-pgvector.md)
