# RAG Local com Python venv

> Setup completo de um pipeline RAG rodando inteiramente na máquina local, sem Docker, para desenvolvimento e experimentação.

---

## Quando usar

- Desenvolvimento e prototipação
- Dados que não podem sair da máquina
- Sem necessidade de escala ou múltiplos usuários
- Quer entender o pipeline sem abstrações de infra

---

## Pré-requisitos

```bash
# Python 3.10 ou 3.11 (recomendado)
python --version

# Criar e ativar virtualenv
python -m venv .venv
source .venv/bin/activate   # Linux/macOS
# .venv\Scripts\activate    # Windows
```

---

## Estrutura de projeto sugerida

```
rag-local/
├── .env                    # variáveis de ambiente (não versionar)
├── .gitignore
├── requirements.txt
├── ingest.py               # script de ingestão
├── query.py                # script de query
├── api.py                  # API FastAPI (opcional)
├── data/
│   └── docs/               # arquivos a indexar
└── storage/
    └── chroma/             # banco vetorial persistido localmente
```

---

## Dependências

```
# requirements.txt
python-dotenv
openai
langchain
langchain-openai
langchain-chroma
chromadb
pypdf
sentence-transformers     # para embeddings locais (opcional)
fastapi                   # API (opcional)
uvicorn                   # servidor ASGI (opcional)
```

```bash
pip install -r requirements.txt
```

---

## Configuração de variáveis de ambiente

```bash
# .env — nunca versionar este arquivo
OPENAI_API_KEY=sk-...
# ou para Ollama local:
# OLLAMA_BASE_URL=http://localhost:11434
```

```python
# Carregamento seguro no código
from dotenv import load_dotenv
import os

load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise ValueError("OPENAI_API_KEY não definida no .env")
```

---

## ingest.py — Indexando documentos

```python
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma

load_dotenv()

# 1. Carregar documentos
loader = PyPDFDirectoryLoader("data/docs/")
documents = loader.load()
print(f"Documentos carregados: {len(documents)} páginas")

# 2. Chunking
splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
    separators=["\n\n", "\n", ".", " ", ""]
)
chunks = splitter.split_documents(documents)
print(f"Chunks criados: {len(chunks)}")

# 3. Embedding e persistência (Chroma local)
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
vectorstore = Chroma.from_documents(
    documents=chunks,
    embedding=embeddings,
    persist_directory="storage/chroma",
    collection_name="base_conhecimento"
)
print("Indexação concluída. Chunks armazenados em storage/chroma/")
```

```bash
python ingest.py
```

---

## query.py — Consultando o pipeline

```python
from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

load_dotenv()

# Carregar vectorstore persistido
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
vectorstore = Chroma(
    persist_directory="storage/chroma",
    embedding_function=embeddings,
    collection_name="base_conhecimento"
)

retriever = vectorstore.as_retriever(search_kwargs={"k": 5})
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

prompt = ChatPromptTemplate.from_template("""
Responda à pergunta abaixo usando apenas as informações do contexto fornecido.
Se a informação não estiver disponível no contexto, diga que não encontrou.

Contexto:
{context}

Pergunta: {question}
Resposta:""")

chain = (
    {"context": retriever | (lambda docs: "\n\n".join(d.page_content for d in docs)),
     "question": RunnablePassthrough()}
    | prompt
    | llm
    | StrOutputParser()
)

if __name__ == "__main__":
    while True:
        question = input("\nPergunta (ctrl+c para sair): ").strip()
        if not question:
            continue
        answer = chain.invoke(question)
        print(f"\nResposta: {answer}")
```

---

## api.py — API local opcional

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
# ... imports do chain acima

load_dotenv()

app = FastAPI(title="RAG Local")

class QueryRequest(BaseModel):
    question: str

class QueryResponse(BaseModel):
    answer: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Pergunta não pode ser vazia")
    answer = chain.invoke(request.question)
    return QueryResponse(answer=answer)
```

```bash
uvicorn api:app --reload --port 8000
# Acesse: http://localhost:8000/docs
```

---

## .gitignore recomendado

```
.env
.venv/
storage/
__pycache__/
*.pyc
data/docs/    # se os docs são privados
```

---

## Leitura seguinte

- [02 Ollama local (modelos sem API)](./02-ollama-local.md)
- [03 Chroma e FAISS local](./03-chroma-faiss-local.md)
- [Docker Compose (próximo passo de escala)](../02-docker/01-docker-compose-basico.md)
