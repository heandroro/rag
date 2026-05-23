# Comparativo de Modelos de Embedding

> Tabela de referência rápida para escolher o modelo certo para cada cenário.

---

## Tabela comparativa

| Modelo | Dimensões | Ctx (tokens) | PT-BR | Hospedagem | Custo | Qualidade |
|---|---|---|---|---|---|---|
| text-embedding-3-small | 1536 (reduz.) | 8.191 | ✅ Boa | API OpenAI | $0.02/1M tok | Alta |
| text-embedding-3-large | 3072 | 8.191 | ✅ Boa | API OpenAI | $0.13/1M tok | Muito alta |
| bge-m3 | 1024 | 8.192 | ✅ Excelente | Local / HF | Gratuito | Muito alta |
| multilingual-e5-large | 1024 | 514 | ✅ Boa | Local / HF | Gratuito | Alta |
| e5-mistral-7b-instruct | 4096 | 32.768 | ✅ Boa | Local (GPU) | Gratuito | Muito alta |
| nomic-embed-text-v1.5 | 768 (reduz.) | 8.192 | ⚠️ Limitado | Local / Ollama | Gratuito | Média-alta |
| mxbai-embed-large | 1024 | 512 | ⚠️ Limitado | Local / Ollama | Gratuito | Alta |
| all-MiniLM-L6-v2 | 384 | 256 | ❌ Ruim | Local | Gratuito | Baixa |
| Cohere embed-v3 | 1024 | 512 | ✅ Boa | API Cohere | $0.10/1M tok | Alta |

**Legenda:**
- ✅ Boa = resultados aceitáveis em produção
- ⚠️ Limitado = funciona, mas com queda de qualidade perceptível em PT-BR
- ❌ Ruim = não recomendado para bases em português

---

## Por cenário de uso

### Dados privados, sem internet (air-gap / LGPD)

**Recomendação: bge-m3 (local)**
- Melhor qualidade multilíngue para rodar localmente
- Requer Python + GPU recomendável (CPU funciona, mais lento)
- Alternativa mais leve: `nomic-embed-text` via Ollama

```
Requisitos de hardware para bge-m3:
- CPU: 8+ cores (lento, mas funciona)
- GPU: 4GB+ VRAM (recomendado)
- RAM: 8GB
```

---

### Produção em nuvem, dados não sensíveis

**Recomendação: text-embedding-3-small (OpenAI)**
- Integração direta com outros serviços OpenAI
- Custo muito baixo
- Sem infraestrutura para gerenciar

---

### Base multilíngue (PT-BR + EN + ES)

**Recomendação: bge-m3 ou multilingual-e5-large**
- bge-m3: melhor qualidade geral
- e5-large: mais leve, mais rápido

---

### Contexto longo (documentos jurídicos, técnicos, PDFs longos)

**Recomendação: bge-m3 ou text-embedding-3-small**
- Context window de 8.192 tokens permite chunks maiores sem truncamento
- Evitar: all-MiniLM (256 tokens) e mxbai-embed-large (512 tokens)

---

### Protótipo rápido, custo mínimo

**Recomendação: nomic-embed-text via Ollama**
- Zero custo, roda local
- Setup: `ollama pull nomic-embed-text`
- Migrar para bge-m3 ou OpenAI quando for para produção

---

## Custo estimado por volume

Calculado para **10 milhões de tokens** (equivale a ~7.500 documentos de tamanho médio):

| Modelo | Custo para 10M tokens |
|---|---|
| text-embedding-3-small | $0.20 |
| text-embedding-3-large | $1.30 |
| Cohere embed-v3 | $1.00 |
| bge-m3 local | $0 (custo de compute) |
| nomic-embed-text local | $0 (custo de compute) |

Para **reindexações frequentes** (base que muda muito), o custo de API acumula — modelos locais se pagam rapidamente.

---

## Impacto do tamanho da dimensão no banco vetorial

Dimensões maiores = vetores mais expressivos, mas mais espaço de armazenamento e latência de busca ligeiramente maior:

```
10.000 chunks × 1536 dims × 4 bytes (float32) = ~61 MB
10.000 chunks × 3072 dims × 4 bytes            = ~123 MB
10.000 chunks × 768 dims × 4 bytes             = ~30 MB

1.000.000 chunks × 1536 dims × 4 bytes         = ~6 GB
```

Para bases muito grandes (> 1M chunks), considere:
- Usar dimensão reduzida (`text-embedding-3-small` com `dimensions=512`)
- Quantização int8 (reduz 4x o espaço com pequena perda de precisão)
- `bge-m3` com 1024 dims (bom equilíbrio)

---

## Benchmarks de referência (MTEB)

O MTEB (Massive Text Embedding Benchmark) é o benchmark padrão para avaliar modelos de embedding:

| Modelo | MTEB Score (média) | Destaque |
|---|---|---|
| text-embedding-3-large | 64.6 | Retrieval EN |
| bge-m3 | 62.7 | Multilingual |
| e5-mistral-7b | 66.6 | Qualidade máxima |
| text-embedding-3-small | 62.3 | Custo-benefício |
| nomic-embed-text-v1.5 | 62.0 | Local grátis |
| all-MiniLM-L6-v2 | 56.3 | Baixo |

> Fonte: [MTEB Leaderboard](https://huggingface.co/spaces/mteb/leaderboard) — verificar data dos dados pois o ranking atualiza com novos modelos

---

## Leitura seguinte

- [01 Por que chunking](../02-chunking/01-por-que-chunking.md)
- [02 Estratégias de chunking](../02-chunking/02-estrategias.md)
