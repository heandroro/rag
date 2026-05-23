# O que são Embeddings

> Embeddings são representações numéricas de texto (ou outros dados) em um espaço vetorial de alta dimensão, onde itens com significados similares ficam geometricamente próximos.

---

## Intuição

Imagine um mapa onde cada palavra, frase ou documento é um ponto no espaço. Textos com significado parecido ficam próximos; textos com significados diferentes ficam longe.

```
       espaço bidimensional (simplificado)
       
       gato ●
            ● felino
       cachorro ●
                ● animal doméstico
                
                              ● banco (financeiro)
                         ● crédito
                    ● juros
```

Na prática, esse espaço tem 768, 1536 ou mais dimensões — mas a lógica é a mesma.

---

## O que um embedding captura

Um modelo de embedding transforma texto em um vetor numérico de dimensão fixa:

```
"O contrato vence em 30 dias"
        ↓ modelo de embedding
[0.021, -0.134, 0.887, 0.445, -0.032, ...]  ← vetor de 1536 números
```

O vetor captura:
- **Semântica** — significado das palavras no contexto
- **Relações sintáticas** — como as palavras se relacionam
- **Conhecimento do domínio** — dependendo do modelo de embedding

O que o vetor *não* captura diretamente:
- Ordem exata das palavras (menos que modelos de sequência)
- Informações fora do corpus de treino do modelo de embedding

---

## Similaridade entre vetores

A proximidade entre dois vetores mede quão parecidos são os textos que eles representam. A métrica mais usada é a **similaridade de cosseno**:

$$\text{cosine\_similarity}(A, B) = \frac{A \cdot B}{\|A\| \cdot \|B\|}$$

- Resultado entre **-1 e 1**
- **1** = idênticos em direção (muito similares)
- **0** = ortogonais (sem relação)
- **-1** = opostos (antônimos semânticos)

Em RAG, comparamos o vetor da query com os vetores dos chunks e retornamos os mais próximos (score mais alto).

```python
# Exemplo de referência
import numpy as np

def cosine_similarity(vec_a, vec_b):
    return np.dot(vec_a, vec_b) / (np.linalg.norm(vec_a) * np.linalg.norm(vec_b))

score = cosine_similarity(query_vector, chunk_vector)
# score = 0.92 → muito similar
# score = 0.31 → pouco similar
```

---

## Como os embeddings são gerados

Os modelos de embedding são redes neurais (geralmente transformers) treinadas com uma tarefa de aprendizado contrastivo:

1. Pares de sentenças semanticamente similares são apresentados como exemplos positivos
2. Pares não relacionados são exemplos negativos
3. O modelo aprende a produzir vetores próximos para pares similares e distantes para pares não relacionados

Esse treinamento é o que faz "contrato de locação" e "acordo de aluguel" ficarem próximos no espaço vetorial.

---

## Embeddings bilíngues e multilíngues

Para bases de dados em português, importa verificar se o modelo tem boa cobertura do idioma:

- **text-embedding-3-small / large** (OpenAI) — multilíngue, cobertura sólida em PT-BR
- **bge-m3** (BAAI) — treinado especificamente para multilingual, excelente em PT-BR
- **e5-multilingual** (Microsoft) — boa cobertura multilíngue
- **nomic-embed-text** (Nomic) — principalmente inglês, cobertura limitada em PT-BR
- **paraphrase-multilingual-mpnet** (SentenceTransformers) — equilibrado para PT-BR

**Regra:** se sua base tem texto em PT-BR, teste o modelo com queries e documentos em português antes de colocar em produção.

---

## O problema do context window dos embeddings

Cada modelo de embedding tem um limite de tokens que consegue processar de uma vez (context window). Texto além desse limite é truncado:

| Modelo | Tokens máximos |
|---|---|
| text-embedding-3-small | 8.191 tokens |
| text-embedding-3-large | 8.191 tokens |
| bge-m3 | 8.192 tokens |
| nomic-embed-text | 8.192 tokens |
| all-MiniLM-L6-v2 | 256 tokens (muito limitado) |

**Implicação para chunking:** se um chunk ultrapassa o limite do modelo de embedding, os tokens excedentes são simplesmente ignorados. Por isso o tamanho do chunk deve sempre ser menor que o context window do modelo.

---

## Bi-encoders vs. Cross-encoders

**Bi-encoders** (usados para embeddings de retrieval):
- Encodam query e documento separadamente
- Resultado: dois vetores independentes
- Vantagem: embeddings dos documentos podem ser pré-calculados e armazenados
- Desvantagem: não captura interações finas entre query e documento

**Cross-encoders** (usados para reranking):
- Processam query e documento juntos em um único pass
- Vantagem: muito mais preciso, captura nuances de relevância
- Desvantagem: não pode ser pré-computado — precisa processar para cada par (query, documento)

```
Retrieval pipeline:
Query → [bi-encoder] → vetor da query
Chunks → [bi-encoder] → vetores dos chunks (pré-computados)
                ↓ similaridade de cosseno → top-k
Top-k chunks → [cross-encoder] → score de relevância → rerank → top-3
```

---

## Embedding de queries vs. embedding de documentos

Alguns modelos usam prefixos diferentes para otimizar a representação:

```python
# bge-m3, e5 — prefixos recomendados
query_text = "query: Qual é o prazo para recurso?"
doc_text   = "passage: O prazo para interpor recurso é de 15 dias úteis..."
```

Isso melhora a qualidade do retrieval porque o modelo foi treinado com esse padrão de distinção. Verifique a documentação do modelo que escolher.

---

## Leitura seguinte

- [02 Modelos de embedding](./02-modelos-de-embedding.md)
- [03 Comparativo de modelos](./03-comparativo-modelos.md)
- [01 Por que chunking](../02-chunking/01-por-que-chunking.md)
