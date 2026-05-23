"""
ingest.py — Ingere URLs ou arquivos locais na base vetorial Chroma.

Uso:
    python ingest.py --url https://docs.exemplo.com/
    python ingest.py --url https://docs.exemplo.com/page --no-crawl
    python ingest.py --dir ./meus-documentos/
    python ingest.py --file ./manual.pdf
"""

import asyncio
import os
from pathlib import Path
from typing import Optional

import typer
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

app = typer.Typer(help="Ingere conteúdo na base vetorial RAG local.")


# ---------------------------------------------------------------------------
# Helpers de configuração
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


def _get_vectorstore(embedding):
    from langchain_community.vectorstores import Chroma
    return Chroma(
        collection_name=os.getenv("CHROMA_COLLECTION", "rag_quickstart"),
        persist_directory=os.getenv("CHROMA_DIR", "./chroma_db"),
        embedding_function=embedding,
    )


def _get_splitter() -> RecursiveCharacterTextSplitter:
    return RecursiveCharacterTextSplitter(
        chunk_size=int(os.getenv("CHUNK_SIZE", 800)),
        chunk_overlap=int(os.getenv("CHUNK_OVERLAP", 100)),
        separators=["\n## ", "\n### ", "\n\n", "\n", " "],
    )


# ---------------------------------------------------------------------------
# Loaders
# ---------------------------------------------------------------------------

async def _carregar_url(url: str, crawl: bool) -> list[Document]:
    from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
    from crawl4ai.deep_crawling import BFSDeepCrawlStrategy

    if crawl:
        config = CrawlerRunConfig(
            deep_crawl_strategy=BFSDeepCrawlStrategy(
                max_depth=3,
                max_pages=200,
                url_pattern=url,
            ),
            exclude_external_links=True,
        )
    else:
        config = CrawlerRunConfig()

    async with AsyncWebCrawler() as crawler:
        results = await crawler.arun(url=url, config=config)

    if not isinstance(results, list):
        results = [results]

    docs = []
    for r in results:
        if r.success and len(r.markdown or "") > 100:
            docs.append(Document(
                page_content=r.markdown,
                metadata={
                    "url": r.url,
                    "title": (r.metadata or {}).get("title", ""),
                    "source": r.url,
                },
            ))
    typer.echo(f"  {len(docs)} página(s) extraída(s) de {url}")
    return docs


def _carregar_dir(caminho: Path) -> list[Document]:
    from langchain_community.document_loaders import (
        DirectoryLoader,
        PyPDFLoader,
        TextLoader,
    )

    loaders = [
        DirectoryLoader(str(caminho), glob="**/*.pdf", loader_cls=PyPDFLoader),
        DirectoryLoader(str(caminho), glob="**/*.md", loader_cls=TextLoader,
                        loader_kwargs={"encoding": "utf-8"}),
        DirectoryLoader(str(caminho), glob="**/*.txt", loader_cls=TextLoader,
                        loader_kwargs={"encoding": "utf-8"}),
    ]
    docs = []
    for loader in loaders:
        try:
            loaded = loader.load()
            docs.extend(loaded)
        except Exception:
            pass

    for d in docs:
        d.metadata.setdefault("source", d.metadata.get("source", str(caminho)))

    typer.echo(f"  {len(docs)} documento(s) carregado(s) de {caminho}")
    return docs


def _carregar_arquivo(caminho: Path) -> list[Document]:
    suffix = caminho.suffix.lower()
    if suffix == ".pdf":
        from langchain_community.document_loaders import PyPDFLoader
        loader = PyPDFLoader(str(caminho))
    else:
        from langchain_community.document_loaders import TextLoader
        loader = TextLoader(str(caminho), encoding="utf-8")

    docs = loader.load()
    for d in docs:
        d.metadata.setdefault("source", str(caminho))
    typer.echo(f"  {len(docs)} página(s)/seção(ões) carregada(s) de {caminho}")
    return docs


# ---------------------------------------------------------------------------
# Indexação
# ---------------------------------------------------------------------------

def _indexar(docs: list[Document]) -> None:
    if not docs:
        typer.echo("Nenhum documento para indexar.", err=True)
        raise typer.Exit(1)

    splitter = _get_splitter()
    chunks = splitter.split_documents(docs)
    typer.echo(f"  {len(chunks)} chunk(s) gerado(s)")

    embedding = _get_embedding()
    vectorstore = _get_vectorstore(embedding)
    vectorstore.add_documents(chunks)
    typer.echo(f"  Base vetorial atualizada em: {os.getenv('CHROMA_DIR', './chroma_db')}")


# ---------------------------------------------------------------------------
# Comandos CLI
# ---------------------------------------------------------------------------

@app.command()
def url(
    target: str = typer.Argument(..., help="URL para indexar"),
    no_crawl: bool = typer.Option(False, "--no-crawl", help="Indexar apenas esta URL, sem seguir links"),
):
    """Indexa uma URL (com crawl recursivo por padrão)."""
    typer.echo(f"Crawling: {target}  (crawl={'não' if no_crawl else 'sim'})")
    docs = asyncio.run(_carregar_url(target, crawl=not no_crawl))
    _indexar(docs)
    typer.echo("Ingestão concluída.")


@app.command()
def dir(
    caminho: Path = typer.Argument(..., help="Pasta com PDFs, Markdown ou TXT"),
):
    """Indexa todos os arquivos de uma pasta."""
    if not caminho.is_dir():
        typer.echo(f"Pasta não encontrada: {caminho}", err=True)
        raise typer.Exit(1)
    typer.echo(f"Carregando arquivos de: {caminho}")
    docs = _carregar_dir(caminho)
    _indexar(docs)
    typer.echo("Ingestão concluída.")


@app.command()
def file(
    caminho: Path = typer.Argument(..., help="Arquivo PDF, Markdown ou TXT"),
):
    """Indexa um único arquivo."""
    if not caminho.is_file():
        typer.echo(f"Arquivo não encontrado: {caminho}", err=True)
        raise typer.Exit(1)
    typer.echo(f"Carregando: {caminho}")
    docs = _carregar_arquivo(caminho)
    _indexar(docs)
    typer.echo("Ingestão concluída.")


if __name__ == "__main__":
    app()
