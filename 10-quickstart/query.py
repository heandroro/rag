"""
query.py — Consulta a base vetorial via linha de comando.

Uso:
    python query.py "como faço para configurar autenticação?"
    python query.py "o que é HNSW?" --k 3
"""

import os
import sys

from dotenv import load_dotenv

load_dotenv()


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


def _get_llm():
    provider = os.getenv("LLM_PROVIDER", "openai").lower()
    if provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            model=os.getenv("OLLAMA_LLM_MODEL", "llama3"),
            temperature=0,
        )
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(
        model=os.getenv("OPENAI_LLM_MODEL", "gpt-4o-mini"),
        temperature=0,
    )


PROMPT_TEMPLATE = """Você é um assistente especializado. Use APENAS o contexto abaixo para responder.
Se a resposta não estiver no contexto, diga "Não encontrei essa informação na base de conhecimento."

Contexto:
{context}

Pergunta: {question}

Resposta:"""


def query(pergunta: str, k: int) -> None:
    from langchain_community.vectorstores import Chroma
    from langchain_core.output_parsers import StrOutputParser
    from langchain_core.prompts import PromptTemplate
    from langchain_core.runnables import RunnablePassthrough

    embedding = _get_embedding()
    vectorstore = Chroma(
        collection_name=os.getenv("CHROMA_COLLECTION", "rag_quickstart"),
        persist_directory=os.getenv("CHROMA_DIR", "./chroma_db"),
        embedding_function=embedding,
    )

    retriever = vectorstore.as_retriever(search_kwargs={"k": k})
    llm = _get_llm()
    prompt = PromptTemplate.from_template(PROMPT_TEMPLATE)

    def formatar_docs(docs):
        return "\n\n---\n\n".join(d.page_content for d in docs)

    chain = (
        {"context": retriever | formatar_docs, "question": RunnablePassthrough()}
        | prompt
        | llm
        | StrOutputParser()
    )

    # Busca os docs com scores para exibir as fontes
    docs_com_score = vectorstore.similarity_search_with_score(pergunta, k=k)

    print("\nResposta:")
    print(" ", chain.invoke(pergunta))

    print("\nFontes:")
    seen = set()
    for i, (doc, score) in enumerate(docs_com_score, 1):
        source = doc.metadata.get("url") or doc.metadata.get("source", "desconhecido")
        if source not in seen:
            seen.add(source)
            print(f"  [{i}] {source}  (score: {1 - score:.2f})")


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Consulta a base vetorial RAG.")
    parser.add_argument("pergunta", nargs="+", help="Pergunta a ser respondida")
    parser.add_argument("--k", type=int, default=int(os.getenv("RETRIEVER_K", 5)),
                        help="Número de chunks a recuperar (padrão: 5)")
    args = parser.parse_args()

    pergunta = " ".join(args.pergunta)
    query(pergunta, args.k)


if __name__ == "__main__":
    main()
