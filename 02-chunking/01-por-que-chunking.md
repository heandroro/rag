# Por que Chunking é Necessário

> Chunking é o processo de dividir documentos em fragmentos menores antes de gerar embeddings. É uma etapa crítica que impacta diretamente a qualidade do retrieval.

---

## O problema fundamental

Modelos de embedding têm um **context window** limitado. Se um documento excede esse limite, os tokens além do limite são simplesmente descartados.

```
Documento: 15.000 tokens
Modelo de embedding: text-embedding-3-small (limite: 8.191 tokens)

Sem chunking:
[tokens 1–8191: embeddados ✅] [tokens 8192–15000: DESCARTADOS ❌]
```

Isso significa que metade do documento desapareceria silenciosamente do índice.

---

## O segundo problema: granularidade de retrieval

Mesmo que o documento coubesse no context window, embedar o documento inteiro cria um vetor que captura o **tema geral** do documento, não os **fatos específicos** dentro dele.

```
Documento: manual de RH (50 páginas)
Embedding do documento inteiro → vetor de "recursos humanos em geral"

Query: "Qual é o prazo para férias?"
→ O vetor da query não é próximo do vetor do manual inteiro
→ Retrieval falha ou retorna o documento irrelevante

Chunks do documento:
...
chunk_42: "Os funcionários têm direito a 30 dias de férias anuais..."
→ Embedding específico sobre férias → muito próximo da query ✅
```

---

## A tensão fundamental do chunking

Existe uma tensão irresolúvel que todo design de chunking precisa equilibrar:

```
Chunk PEQUENO                    Chunk GRANDE
├── Alta precisão de retrieval   ├── Mais contexto por chunk
├── Embedding mais específico    ├── Menos chunks no índice
├── Menos contexto ao LLM        ├── Embedding mais genérico
└── Mais chunks no índice        └── Retrieval menos preciso
```

Não existe tamanho ideal universal. O tamanho certo depende do tipo de documento, do tipo de query e do modelo de embedding.

---

## O overlap (sobreposição)

Chunks consecutivos compartilham um trecho de texto em suas bordas. Isso preserva contexto nas fronteiras:

```
Texto original:
"...A vigência do contrato é de 12 meses [FRONTEIRA] podendo ser renovado 
por igual período mediante notificação..."

Sem overlap:
chunk_1: "...A vigência do contrato é de 12 meses"
chunk_2: "podendo ser renovado por igual período mediante notificação..."

Query: "Como renovar o contrato?"
→ chunk_2 não menciona "contrato" — pode perder relevância no embedding

Com overlap de 50 tokens:
chunk_1: "...A vigência do contrato é de 12 meses podendo ser renovado..."
chunk_2: "...vigência do contrato é de 12 meses podendo ser renovado por igual período..."
→ Ambos os chunks contêm contexto sobre renovação de contrato ✅
```

**Overlap típico:** 10–20% do tamanho do chunk. Para chunk de 512 tokens, use overlap de 50–100 tokens.

---

## O problema do lost-in-the-middle

Mesmo com janelas de contexto longas (200k tokens), LLMs perdem qualidade com informações no meio do contexto. Pesquisa do Stanford (Liu et al., 2023) mostrou degradação significativa de performance quando informações relevantes estão na posição central do contexto.

**Implicação:** recuperar chunks pequenos e precisos é melhor do que jogar documentos inteiros no contexto — mesmo que o documento caiba.

---

## Regras práticas para começar

| Tipo de conteúdo | Tamanho recomendado | Overlap |
|---|---|---|
| Artigos curtos, FAQs | 256–512 tokens | 50 tokens |
| Documentos técnicos, manuais | 512–1024 tokens | 100 tokens |
| Livros, relatórios longos | 1024 tokens | 200 tokens |
| Código-fonte | 512 tokens (por função/bloco) | 0–50 tokens |
| Tabelas e dados estruturados | Linha por linha ou bloco | 0 |

**Ponto de partida:** comece com 512 tokens e overlap de 50. Meça a qualidade com RAGAS ou avaliação manual. Ajuste baseado nos resultados.

---

## Leitura seguinte

- [02 Estratégias de chunking](./02-estrategias.md)
- [03 Guia de escolha de chunking](./03-guia-de-escolha.md)
