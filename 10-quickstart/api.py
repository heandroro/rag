"""
api.py — API FastAPI com chatbot RAG e streaming via Server-Sent Events.

Uso:
    uvicorn api:app --reload --port 8000

Endpoints:
    POST /chat              — envia mensagem, recebe resposta em stream
    DELETE /chat/{session}  — limpa histórico de uma sessão
    GET  /health            — health check
"""

import os
from collections import defaultdict
from typing import AsyncGenerator

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

load_dotenv()

app = FastAPI(title="RAG Quickstart API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # restrinja em produção
    allow_methods=["*"],
    allow_headers=["*"],
)

# Histórico de conversas em memória: session_id → lista de mensagens
_historico: dict[str, list[dict]] = defaultdict(list)


# ---------------------------------------------------------------------------
# Helpers de configuração (mesmos do query.py)
# ---------------------------------------------------------------------------

def _get_embedding():
    provider = os.getenv("EMBEDDING_PROVIDER", "openai").lower()
    if provider == "ollama":
        from langchain_ollama import OllamaEmbeddings
        return OllamaEmbeddings(
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            model=os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text"),
        )
    from langchain_openai import OpenAIEmbeddings
    return OpenAIEmbeddings(model=os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-small"))


def _get_llm(streaming: bool = False):
    provider = os.getenv("LLM_PROVIDER", "openai").lower()
    if provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            model=os.getenv("OLLAMA_LLM_MODEL", "llama3"),
            temperature=0,
            streaming=streaming,
        )
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(
        model=os.getenv("OPENAI_LLM_MODEL", "gpt-4o-mini"),
        temperature=0,
        streaming=streaming,
    )


def _get_vectorstore():
    from langchain_community.vectorstores import Chroma
    return Chroma(
        collection_name=os.getenv("CHROMA_COLLECTION", "rag_quickstart"),
        persist_directory=os.getenv("CHROMA_DIR", "./chroma_db"),
        embedding_function=_get_embedding(),
    )


SYSTEM_PROMPT = """Você é um assistente especializado. Use APENAS o contexto fornecido para responder.
Se a resposta não estiver no contexto, diga "Não encontrei essa informação na base de conhecimento."
Seja direto e objetivo. Cite a fonte quando relevante."""

PROMPT_COM_CONTEXTO = """Contexto recuperado:
{context}

---
Histórico da conversa:
{historico}

Pergunta atual: {pergunta}"""


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    session_id: str
    message: str


# ---------------------------------------------------------------------------
# Lógica de RAG
# ---------------------------------------------------------------------------

def _formatar_historico(mensagens: list[dict]) -> str:
    if not mensagens:
        return "(sem histórico)"
    linhas = []
    for m in mensagens[-6:]:  # últimas 6 mensagens (3 turnos)
        papel = "Usuário" if m["role"] == "user" else "Assistente"
        linhas.append(f"{papel}: {m['content']}")
    return "\n".join(linhas)


async def _gerar_resposta(session_id: str, pergunta: str) -> AsyncGenerator[str, None]:
    from langchain_core.messages import HumanMessage, SystemMessage

    vectorstore = _get_vectorstore()
    k = int(os.getenv("RETRIEVER_K", 5))
    docs = vectorstore.similarity_search(pergunta, k=k)

    contexto = "\n\n---\n\n".join(d.page_content for d in docs)
    historico_fmt = _formatar_historico(_historico[session_id])

    mensagem_usuario = PROMPT_COM_CONTEXTO.format(
        context=contexto,
        historico=historico_fmt,
        pergunta=pergunta,
    )

    llm = _get_llm(streaming=True)
    mensagens = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=mensagem_usuario),
    ]

    resposta_completa = []
    async for chunk in llm.astream(mensagens):
        token = chunk.content
        if token:
            resposta_completa.append(token)
            yield token

    # Salva no histórico apenas após a resposta completa
    _historico[session_id].append({"role": "user", "content": pergunta})
    _historico[session_id].append({"role": "assistant", "content": "".join(resposta_completa)})

    # Mantém histórico limitado (últimas 20 mensagens)
    if len(_historico[session_id]) > 20:
        _historico[session_id] = _historico[session_id][-20:]


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat")
async def chat(req: ChatRequest):
    """Envia uma mensagem e recebe a resposta em streaming (SSE)."""
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Mensagem não pode ser vazia.")

    async def event_generator():
        async for token in _gerar_resposta(req.session_id, req.message):
            yield {"data": token}
        yield {"data": "[DONE]"}

    return EventSourceResponse(event_generator())


@app.delete("/chat/{session_id}")
def limpar_historico(session_id: str):
    """Remove o histórico de uma sessão."""
    _historico.pop(session_id, None)
    return {"status": "ok", "session_id": session_id}
