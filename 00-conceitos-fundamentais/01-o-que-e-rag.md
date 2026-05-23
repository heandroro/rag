# O que é RAG (Retrieval-Augmented Generation)

> **Definição:** RAG é uma técnica que conecta um modelo de linguagem (LLM) a uma fonte de dados externa em tempo de execução, de modo que as respostas geradas sejam fundamentadas em informações atuais, privadas ou específicas do domínio.

---

## Origem e contexto

O termo foi formalizado no paper **"Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks"** (Lewis et al., Facebook AI Research, 2020). A ideia central: em vez de treinar o modelo para memorizar fatos, ensine-o a *buscar* fatos antes de responder.

Antes do RAG, as alternativas eram:
- **Fine-tuning** — treinar o modelo com novos dados (caro, lento, dados congelam no tempo)
- **Context stuffing** — colocar todo o documento no contexto do LLM (limitado pelo tamanho da janela, caro por token)

O RAG surgiu como um meio-termo mais econômico, flexível e dinâmico.

---

## Por que os LLMs precisam de RAG

Os modelos fundacionais têm limitações estruturais que o RAG resolve diretamente:

| Limitação do LLM | Como o RAG resolve |
|---|---|
| **Knowledge cutoff** — sabe só o que existia até a data de treino | Recupera informações em tempo real antes de responder |
| **Dados privados** — não foi treinado com seus dados internos | Indexa e busca em sua base privada |
| **Alucinação** — inventa respostas com confiança | Ancora a geração em trechos recuperados e verificáveis |
| **Sem citação de fontes** — não sabe de onde vem a resposta | Retorna os chunks que embasaram a resposta |
| **Custo de contexto** — colocar tudo na janela é caro | Recupera só os trechos relevantes (top-k) |

---

## Os 4 componentes do pipeline RAG

```
Documento           Query do usuário
    │                     │
    ▼                     ▼
┌──────────────┐   ┌──────────────┐
│  1. INGESTÃO │   │  2. RETRIEVAL│
│  - Carrega   │   │  - Embed query│
│  - Chunka    │   │  - Busca top-k│
│  - Embeda    │──▶│  - Rerank     │
│  - Armazena  │   └──────┬───────┘
└──────────────┘          │
                          ▼
                  ┌──────────────┐
                  │3. AUGMENTATION│
                  │  - Monta prompt│
                  │  com contexto  │
                  └──────┬───────┘
                         │
                         ▼
                  ┌──────────────┐
                  │4. GENERATION │
                  │  - LLM gera  │
                  │  resposta    │
                  │  fundamentada│
                  └──────────────┘
```

### 1. Ingestão (Ingestion)
Processo offline de preparação dos documentos. Envolve:
- Carregar arquivos (PDF, DOCX, HTML, Markdown, bancos de dados)
- Limpar e normalizar o texto
- Dividir em chunks (fragmentos menores)
- Gerar embeddings para cada chunk
- Armazenar os vetores em um banco vetorial

### 2. Recuperação (Retrieval)
Processo online, ocorre a cada query do usuário:
- A pergunta do usuário é convertida em vetor (usando o mesmo modelo de embedding)
- O banco vetorial retorna os `top-k` chunks mais similares
- Opcionalmente, um modelo de reranking ordena os resultados por relevância real

### 3. Aumento (Augmentation)
O contexto recuperado é injetado no prompt que vai para o LLM:

```
PERGUNTA: {pergunta do usuário}

CONTEXTO:
{chunk 1 recuperado}
{chunk 2 recuperado}
{chunk 3 recuperado}

Use apenas o CONTEXTO acima para responder à PERGUNTA.
Se o contexto não contiver a resposta, diga que não sabe.
```

### 4. Geração (Generation)
O LLM recebe o prompt aumentado e gera uma resposta fundamentada nos trechos recuperados. A chance de alucinação cai significativamente porque o modelo tem evidências concretas no contexto.

---

## RAG vs. alternativas — resumo rápido

```
                     Custo    Latência   Dados frescos   Privacidade
Fine-tuning          Alto     Baixa      Não             Alta
Context stuffing     Médio    Alta       Sim             Alta
RAG (simples)        Baixo    Média      Sim             Alta
RAG (agentic)        Médio    Alta       Sim             Alta
```

Para a decisão detalhada, consulte: [02 Quando usar RAG](./02-quando-usar-rag.md)

---

## Evolução: do RAG simples ao RAG agêntico

O RAG evoluiu em gerações:

**RAG Naïve (2020–2022)**
Pipeline linear: ingere → busca → responde. Sem reranking, sem roteamento.

**RAG Avançado (2022–2023)**
Adição de reranking, hybrid search (denso + esparso), HyDE, multi-query, chunking semântico.

**RAG Modular (2023–2024)**
Componentes intercambiáveis, avaliação com RAGAS, pipelines configuráveis por framework (LlamaIndex, LangChain).

**Agentic RAG (2024–presente)**
O LLM atua como agente orquestrando o pipeline: decide *quando* buscar, *em qual índice*, *quantas vezes*, e *como validar* o resultado. Ver: [07 Agentic RAG](../05-tecnicas-avancadas/07-agentic-rag.md)

---

## Leitura seguinte

- [02 Quando usar RAG](./02-quando-usar-rag.md)
- [03 Anatomia do pipeline](./03-anatomia-do-pipeline.md)
- [04 Árvore de decisão](./04-arvore-de-decisao.md)
