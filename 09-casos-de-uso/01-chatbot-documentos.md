# Caso de Uso: Chatbot sobre Documentos

> Pipeline completo de um chatbot com histórico de conversa, streaming e RAG sobre uma base de documentos.

---

## Arquitetura

```
Usuário
  │  mensagem
  ▼
FastAPI /chat endpoint
  │
  ├── Reformular query com histórico (LLM)
  │       "dado o histórico, o que o usuário realmente pergunta?"
  │
  ├── Retrieval (busca vetorial)
  │
  ├── Augmentation (montar contexto)
  │
  └── Generation (LLM com streaming)
          │
          ▼
      Resposta (SSE stream)
```

---

## Componentes necessários

```bash
pip install fastapi uvicorn langchain langchain-openai langchain-chroma chromadb sse-starlette
```

---

## Ingestão (uma vez, antes do chatbot)

```python
# ingest.py
from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma

loader = PyPDFDirectoryLoader("docs/")
docs = loader.load()

splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
chunks = splitter.split_documents(docs)

Chroma.from_documents(
    documents=chunks,
    embedding=OpenAIEmbeddings(model="text-embedding-3-small"),
    persist_directory="storage/chroma",
    collection_name="chatbot_docs"
)
print(f"Indexados {len(chunks)} chunks")
```

---

## API com histórico de conversa

```python
# main.py
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, field_validator
from typing import List
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
import json

app = FastAPI()

# Pipeline (inicializado uma vez)
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
vectorstore = Chroma(
    persist_directory="storage/chroma",
    embedding_function=embeddings,
    collection_name="chatbot_docs"
)
retriever = vectorstore.as_retriever(search_kwargs={"k": 5})
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, streaming=True)

# Prompt para reformular a query com base no histórico
contextualize_prompt = ChatPromptTemplate.from_messages([
    ("system",
     "Dado o histórico da conversa e a última pergunta do usuário, "
     "reformule a pergunta de forma independente do histórico, de modo que "
     "ela possa ser compreendida sem o contexto anterior. "
     "Se a pergunta já for independente, retorne-a sem alterações."),
    MessagesPlaceholder("chat_history"),
    ("human", "{question}")
])

# Prompt de resposta final
answer_prompt = ChatPromptTemplate.from_messages([
    ("system",
     "Você é um assistente de documentação. Responda à pergunta usando "
     "apenas o contexto dos documentos abaixo. Se não encontrar a informação, "
     "diga claramente que não está disponível nos documentos.\n\n"
     "Contexto:\n{context}"),
    MessagesPlaceholder("chat_history"),
    ("human", "{question}")
])

def format_history(messages: list) -> list:
    result = []
    for m in messages:
        if m["role"] == "user":
            result.append(HumanMessage(content=m["content"]))
        else:
            result.append(AIMessage(content=m["content"]))
    return result

class Message(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    question: str
    history: List[Message] = []

    @field_validator("question")
    @classmethod
    def validate_question(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("Pergunta não pode ser vazia")
        if len(v) > 2000:
            raise ValueError("Pergunta muito longa")
        return v

@app.post("/chat")
async def chat(request: ChatRequest):
    chat_history = format_history([m.model_dump() for m in request.history])

    # 1. Reformular query com contexto do histórico
    contextualize_chain = contextualize_prompt | llm | StrOutputParser()
    standalone_question = contextualize_chain.invoke({
        "question": request.question,
        "chat_history": chat_history
    })

    # 2. Recuperar contexto
    docs = retriever.invoke(standalone_question)
    context = "\n\n".join(d.page_content for d in docs)

    # 3. Gerar resposta com streaming
    answer_chain = answer_prompt | llm

    async def stream_response():
        async for chunk in answer_chain.astream({
            "question": request.question,
            "context": context,
            "chat_history": chat_history
        }):
            if chunk.content:
                yield f"data: {json.dumps({'delta': chunk.content})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(stream_response(), media_type="text/event-stream")

@app.get("/health")
def health():
    return {"status": "ok"}
```

---

## Interface simples com Streamlit

```python
# app_streamlit.py
import streamlit as st
import requests
import json

st.title("Chatbot de Documentos")

if "messages" not in st.session_state:
    st.session_state.messages = []

# Mostrar histórico
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# Input
if question := st.chat_input("Faça uma pergunta sobre os documentos..."):
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.write(question)

    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_response = ""

        response = requests.post(
            "http://localhost:8000/chat",
            json={"question": question, "history": st.session_state.messages[:-1]},
            stream=True
        )

        for line in response.iter_lines():
            if line and line.startswith(b"data: "):
                data = line[6:].decode()
                if data == "[DONE]":
                    break
                chunk = json.loads(data)
                full_response += chunk.get("delta", "")
                placeholder.write(full_response)

    st.session_state.messages.append({"role": "assistant", "content": full_response})
```

```bash
# Rodar
uvicorn main:app --reload --port 8000 &
streamlit run app_streamlit.py
```

---

## Leitura seguinte

- [Busca semântica](./02-busca-semantica.md)
- [Agente RAG](./03-agente-rag.md)
