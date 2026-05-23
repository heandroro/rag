# HyDE — Hypothetical Document Embeddings

> Gera um documento hipotético como resposta à query, depois usa o embedding desse documento para buscar na base real.

---

## A intuição

O problema fundamental da busca vetorial em RAG é que **a query e os documentos têm formas muito diferentes**:

```
Query:    "Qual é o prazo para recurso administrativo?"
          → Curta, interrogativa, vaga

Documento relevante:
          "...O prazo para interposição de recurso administrativo é de 30 (trinta) dias 
           úteis, contados da data de ciência do ato, conforme previsto no art. 59 da 
           Lei nº 9.784/99..."
          → Longo, afirmativo, específico, com termos formais
```

HyDE propõe: em vez de buscar com a query, peça ao LLM para gerar **como seria um documento que responde à query**, e busque com o embedding desse documento hipotético.

---

## Mecanismo

```
Query original: "Qual é o prazo para recurso administrativo?"
        │
        ▼
  LLM gera documento hipotético (sem acesso à base real):
  "O prazo para recurso administrativo é geralmente de 15 a 30 dias,
   contados da notificação, dependendo da legislação aplicável..."
        │
        ▼
  embed(documento_hipotético) → vetor de busca
        │
        ▼
  Busca vetorial na base real com esse vetor
  → Encontra documentos com vocabulário e estilo similar ao hipotético
        │
        ▼
  Top-k chunks reais → LLM gera resposta final baseada em evidências reais
```

**Por que funciona:** o documento hipotético e os documentos reais da base são do mesmo tipo (texto informativo/assertivo), então o espaço vetorial os aproxima melhor do que aproximaria a query interrogativa.

---

## Implementação com LlamaIndex

```python
from llama_index.core.indices.query.query_transform import HyDEQueryTransform
from llama_index.core.query_engine import TransformQueryEngine
from llama_index.core import VectorStoreIndex

index = VectorStoreIndex.from_documents(docs)
base_query_engine = index.as_query_engine(similarity_top_k=5)

# Transformação HyDE
hyde_transform = HyDEQueryTransform(
    llm=llm,
    include_original=True  # também busca com a query original (hybrid)
)

# Aplica a transformação antes do retrieval
hyde_query_engine = TransformQueryEngine(
    base_query_engine,
    query_transform=hyde_transform
)

response = hyde_query_engine.query(
    "Qual é o prazo para recurso administrativo?"
)
```

---

## Implementação manual com LangChain

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.output_parsers import StrOutputParser

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

hyde_prompt = ChatPromptTemplate.from_template("""Escreva um parágrafo informativo que responda 
à pergunta abaixo como se fosse um trecho de um documento oficial ou manual.
Não diga que não sabe — escreva como se soubesse a resposta.

Pergunta: {question}

Parágrafo:""")

hyde_chain = hyde_prompt | llm | StrOutputParser()

def hyde_retrieve(question: str, vectorstore, k: int = 5):
    # Gera documento hipotético
    hypothetical_doc = hyde_chain.invoke({"question": question})
    
    # Busca usando o embedding do documento hipotético
    query_embedding = embeddings.embed_query(hypothetical_doc)
    docs = vectorstore.similarity_search_by_vector(query_embedding, k=k)
    
    return docs

docs = hyde_retrieve("Qual é o prazo para recurso administrativo?", vectorstore)
```

---

## Quando HyDE funciona bem

| Cenário | Resultado |
|---|---|
| Documentos formais (legislação, contratos, manuais técnicos) | ✅ Excelente |
| Base com terminologia muito específica do domínio | ✅ Bom |
| Base pequena com documentos simples | ⚠️ Overhead não justificado |
| Queries já são assertivas (não interrogativas) | ❌ Pouco ganho |
| Base em idioma diferente do LLM | ⚠️ Testar — pode degradar |

---

## Riscos do HyDE

**Alucinação na geração do hipotético:** o LLM pode gerar um documento hipotético factualmente errado. Isso não importa para o retrieval (o embedding do texto errado ainda pode estar próximo dos documentos corretos), mas pode confundir se você não tiver cuidado de usar apenas os documentos reais na resposta final.

**Mitigação:** sempre use o documento hipotético só para busca, nunca na geração da resposta final. O LLM deve responder baseado nos chunks reais recuperados.

---

## HyDE vs. Multi-Query

| Aspecto | HyDE | Multi-Query |
|---|---|---|
| **Estratégia** | Transforma a query em documento | Gera variações da query |
| **Chamadas extras ao LLM** | 1 (gerar doc hipotético) | 1 (gerar N variações) |
| **Melhor para** | Queries interrogativas vs. bases assertivas | Vocabulário variado do usuário |
| **Combinável?** | ✅ Sim — aplicar ambos juntos |

---

## Leitura seguinte

- [07 Agentic RAG](./07-agentic-rag.md)
- [06 Avaliação / RAGAS](../06-avaliacao/01-metricas-ragas.md)
