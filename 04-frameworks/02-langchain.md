# LangChain

> O ecossistema mais amplo para construir aplicações com LLMs. Referência principal para RAG com LCEL, agentes e integrações com centenas de ferramentas.

---

## Filosofia e arquitetura

LangChain é construído em torno de **chains** — pipelines de componentes que processam dados em sequência. Com a introdução do **LCEL (LangChain Expression Language)**, chains são compostas usando o operador `|` (pipe), inspirado em Unix.

```
input → retriever | prompt | llm | output_parser → output
```

A grande força do LangChain é o **ecossistema**: integrações com 200+ LLMs, 50+ vector stores, e uma biblioteca enorme de retrievers, tools e agents.

---

## Instalação

```bash
pip install langchain langchain-openai langchain-community
pip install langchain-chroma    # ChromaDB
pip install langchain-qdrant    # Qdrant
```

---

## Pipeline RAG básico com LCEL

```python
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

# 1. Carregar e chunkar
loader = PyPDFLoader("documento.pdf")
docs = loader.load()

splitter = RecursiveCharacterTextSplitter(chunk_size=512, chunk_overlap=50)
chunks = splitter.split_documents(docs)

# 2. Indexar
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
vectorstore = Chroma.from_documents(chunks, embeddings, persist_directory="./chroma")

# 3. Retriever
retriever = vectorstore.as_retriever(search_kwargs={"k": 5})

# 4. Prompt
prompt = ChatPromptTemplate.from_template("""
Responda à pergunta usando apenas o contexto abaixo.
Se não souber a resposta, diga que não sabe.

Contexto: {context}

Pergunta: {question}
""")

# 5. LLM
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

# 6. Chain LCEL
def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)

chain = (
    {"context": retriever | format_docs, "question": RunnablePassthrough()}
    | prompt
    | llm
    | StrOutputParser()
)

# Executar
response = chain.invoke("Qual é a política de férias?")
```

---

## Retornando fontes junto com a resposta

```python
from langchain_core.runnables import RunnableParallel

rag_chain_with_sources = RunnableParallel(
    {"context": retriever, "question": RunnablePassthrough()}
).assign(answer=prompt | llm | StrOutputParser())

result = rag_chain_with_sources.invoke("Qual é o prazo de recurso?")
print(result["answer"])
print(result["context"])  # lista de Documents com metadados
```

---

## Retrievers avançados

### MultiQueryRetriever

Gera múltiplas variações da query e combina os resultados:

```python
from langchain.retrievers.multi_query import MultiQueryRetriever

retriever_mq = MultiQueryRetriever.from_llm(
    retriever=vectorstore.as_retriever(),
    llm=llm
)

# A query "prazo recurso" gera internamente:
# 1. "prazo para interpor recurso administrativo"
# 2. "tempo máximo para recorrer de decisão"
# 3. "deadline para contestar"
# → resultados de todas são combinados e deduplicados
```

### EnsembleRetriever (Hybrid Search)

Combina busca vetorial com BM25:

```python
from langchain.retrievers import EnsembleRetriever, BM25Retriever

# BM25 a partir dos mesmos documentos
bm25_retriever = BM25Retriever.from_documents(chunks)
bm25_retriever.k = 5

# Vector retriever
vector_retriever = vectorstore.as_retriever(search_kwargs={"k": 5})

# Ensemble: 50% BM25, 50% vetorial
ensemble_retriever = EnsembleRetriever(
    retrievers=[bm25_retriever, vector_retriever],
    weights=[0.5, 0.5]
)
```

### ContextualCompressionRetriever (Reranking)

Comprime ou filtra os chunks recuperados antes de enviar ao LLM:

```python
from langchain.retrievers import ContextualCompressionRetriever
from langchain.retrievers.document_compressors import CrossEncoderReranker
from langchain_community.cross_encoders import HuggingFaceCrossEncoder

reranker_model = HuggingFaceCrossEncoder(model_name="BAAI/bge-reranker-base")
compressor = CrossEncoderReranker(model=reranker_model, top_n=3)

compression_retriever = ContextualCompressionRetriever(
    base_compressor=compressor,
    base_retriever=retriever
)
```

---

## Conversational RAG (memória de conversa)

```python
from langchain.chains import create_history_aware_retriever, create_retrieval_chain
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory

# 1. Retriever que leva o histórico em conta
contextualize_q_prompt = ChatPromptTemplate.from_messages([
    ("system", "Dado o histórico de conversa e a última pergunta do usuário, "
               "reformule a pergunta para ser compreensível sem o histórico."),
    ("placeholder", "{chat_history}"),
    ("human", "{input}"),
])

history_aware_retriever = create_history_aware_retriever(
    llm, retriever, contextualize_q_prompt
)

# 2. Chain de Q&A com histórico
qa_prompt = ChatPromptTemplate.from_messages([
    ("system", "Responda usando apenas o contexto abaixo:\n\n{context}"),
    ("placeholder", "{chat_history}"),
    ("human", "{input}"),
])

question_answer_chain = create_stuff_documents_chain(llm, qa_prompt)
rag_chain = create_retrieval_chain(history_aware_retriever, question_answer_chain)

# 3. Adicionar gerenciamento de sessão
store = {}
def get_session_history(session_id: str) -> ChatMessageHistory:
    if session_id not in store:
        store[session_id] = ChatMessageHistory()
    return store[session_id]

conversational_rag = RunnableWithMessageHistory(
    rag_chain,
    get_session_history,
    input_messages_key="input",
    history_messages_key="chat_history",
    output_messages_key="answer"
)

# Uso
response = conversational_rag.invoke(
    {"input": "Qual é a política de férias?"},
    config={"configurable": {"session_id": "usuario_123"}}
)
```

---

## Streaming

```python
# LCEL suporta streaming nativamente
for chunk in chain.stream("Qual é o prazo?"):
    print(chunk, end="", flush=True)
```

---

## Pontos fortes do LangChain

- **Ecossistema:** 200+ integrações — conecta qualquer LLM, vector store, ferramenta
- **Agentes:** o framework mais maduro para agentes com ferramentas
- **LCEL:** composição de pipelines expressiva e clara
- **Observabilidade:** LangSmith para debug, traces e avaliação
- **Comunidade:** documentação extensa, tutoriais abundantes

---

## Pontos fracos do LangChain

- Abstrações de alto nível escondem o que está acontecendo (debug difícil sem LangSmith)
- Instabilidade histórica da API (melhora a cada versão)
- RAG avançado (hierárquico, sub-questions) requer mais código que LlamaIndex

---

## Leitura seguinte

- [03 Comparativo de frameworks](./03-comparativo.md)
- [01 Hybrid Search](../05-tecnicas-avancadas/01-hybrid-search.md)
- [04 Multi-Query Retriever](../05-tecnicas-avancadas/04-multi-query.md)
