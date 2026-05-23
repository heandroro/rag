# Quando usar RAG

> Este guia ajuda a decidir entre RAG, fine-tuning e context stuffing — e dentro do RAG, qual nível de complexidade é necessário.

---

## A pergunta central

Antes de implementar qualquer coisa, responda:

> **"O problema é de conhecimento ou de comportamento?"**

- **Conhecimento** = o modelo não sabe *o quê* responder (dados privados, informações recentes, base de conhecimento específica) → **RAG**
- **Comportamento** = o modelo não sabe *como* responder (estilo, formato, vocabulário do domínio, raciocínio específico) → **Fine-tuning**

Na maioria dos casos práticos de empresas, o problema é de conhecimento. RAG é a resposta.

---

## Comparativo das três abordagens

### RAG (Retrieval-Augmented Generation)

**Como funciona:** Indexa documentos em um banco vetorial. Na hora da query, recupera os trechos relevantes e os injeta no contexto do LLM antes de gerar a resposta.

**Quando usar:**
- Dados que mudam com frequência (preços, políticas, documentos atualizados)
- Base de conhecimento privada que não pode ser enviada para treino
- Necessidade de citar fontes e rastrear de onde veio a resposta
- Prototipação rápida (horas, não semanas)
- Múltiplas bases de dados que precisam ser consultadas

**Limitações:**
- Qualidade depende da qualidade do retrieval (garbage in, garbage out)
- Adiciona latência (tempo de busca + reranking)
- Requer manutenção do índice quando os documentos mudam
- Não melhora o raciocínio base do modelo

---

### Fine-tuning

**Como funciona:** Retreina o modelo (ou camadas dele) com dados específicos do domínio. O conhecimento fica "dentro" dos pesos do modelo.

**Quando usar:**
- Estilo de escrita muito específico (tom legal, médico, jornalístico)
- Formato de saída rígido e repetitivo (geração de código em padrão interno, extração estruturada)
- Vocabulário ou siglas do domínio que o modelo base ignora
- Volume de inferências altíssimo onde economizar tokens de contexto importa

**Limitações:**
- Caro e lento para treinar e retreinar
- Dados ficam "congelados" no tempo — precisa retreinar para atualizar
- Não resolve o problema de dados privados que não podem ser no dataset de treino
- Pode causar *catastrophic forgetting* (modelo esquece capacidades gerais)

**Regra prática:** Fine-tuning raramente resolve o que RAG já resolve. Combine os dois apenas quando o comportamento *e* o conhecimento precisam ser ajustados.

---

### Context Stuffing (Prompt com documento completo)

**Como funciona:** Coloca o documento inteiro (ou seções grandes) diretamente na janela de contexto do LLM.

**Quando usar:**
- Documento único e curto (< 50 páginas)
- Análise one-shot onde a latência não importa
- Protótipo rápido antes de implementar RAG
- Modelos com janela longa (Gemini 1.5 Pro com 1M tokens, Claude 3 com 200k) onde o documento cabe inteiro

**Limitações:**
- Custo proporcional ao tamanho do contexto (caro em produção com alto volume)
- *Lost-in-the-middle problem*: LLMs performam pior com informações no meio de contextos longos
- Não escala para múltiplos documentos ou base de conhecimento grande
- Latência alta (tokens de contexto aumentam o tempo de resposta)

---

## Matriz de decisão

```
                    Dados mudam   Dados    Citar    Volume    Custo    Tempo de
                    com frequência privados fontes  alto      baixo    setup
                    
RAG simples            ✅           ✅       ✅       ✅        ✅       Horas
RAG avançado           ✅           ✅       ✅       ✅        Médio    Dias
Fine-tuning            ❌           Parcial  ❌       ✅        ❌       Semanas
Context stuffing       ✅           ✅       Parcial  ❌        ❌       Minutos
Fine-tuning + RAG      ✅           ✅       ✅       ✅        ❌       Semanas
```

---

## Dentro do RAG: qual nível de complexidade?

Nem todo RAG precisa ser complexo. Use o nível mais simples que resolve o seu problema.

### Nível 1 — RAG Básico
**Pipeline:** `load → chunk → embed → store → query → embed query → similarity search → generate`

**Use quando:**
- Base de conhecimento < 10 mil documentos
- Perguntas diretas com respostas em um único trecho
- Time sem experiência em RAG — começar aqui e iterar

**Ferramentas:** LlamaIndex `VectorStoreIndex`, LangChain `RetrievalQA`, Chroma ou FAISS como vector store

---

### Nível 2 — RAG com Reranking
Adiciona um cross-encoder para reordenar os chunks recuperados.

**Use quando:**
- Precisão das respostas está abaixo do esperado
- Top-k retorna muitos chunks irrelevantes
- Domínio com linguagem técnica onde a similaridade semântica simples falha

---

### Nível 3 — RAG com Hybrid Search
Combina busca semântica (vetorial) com busca lexical (BM25/sparse vectors).

**Use quando:**
- Base contém nomes próprios, siglas ou termos técnicos específicos
- Usuários usam linguagem exata (nomes de produtos, SKUs, IDs)
- Precision baixa com busca vetorial pura

---

### Nível 4 — RAG Avançado
Sub-question decomposition, HyDE, query routing, multi-index.

**Use quando:**
- Perguntas complexas que cruzam múltiplas bases de dados
- Base de conhecimento heterogênea (RH + Financeiro + Técnico)
- Usuários fazem perguntas analíticas ("compare X com Y", "liste todos os...")

---

### Nível 5 — Agentic RAG
O LLM decide quando, onde e quantas vezes buscar.

**Use quando:**
- Workflows multi-etapa onde a necessidade de informação é dinâmica
- Integração com ferramentas externas (API, banco de dados, calculadora)
- Casos de uso de pesquisa autônoma

---

## Anti-padrões: quando *não* usar RAG

- **Base de conhecimento vazia ou mal estruturada** — RAG não melhora dados ruins
- **Perguntas que exigem raciocínio sobre toda a base** ("quantos documentos mencionam X?") — use search + aggregation tradicional
- **Respostas que dependem de lógica, não de recuperação** ("calcule a média de...") — use code execution ou ferramentas, não RAG
- **Volume muito baixo com documentos que cabem no contexto** — context stuffing é mais simples
- **Dados que mudam a cada segundo** — manutenção do índice em tempo real tem custo e complexidade altos

---

## Leitura seguinte

- [03 Anatomia do pipeline](./03-anatomia-do-pipeline.md)
- [04 Árvore de decisão](./04-arvore-de-decisao.md)
- [07 Deployment — Guia de escolha](../07-deployment/00-guia-de-escolha.md)
