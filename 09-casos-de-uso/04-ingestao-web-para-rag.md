# Ingestão Web para RAG — Extrair Documentação de Sites

> Como transformar qualquer site, documentação ou portal em uma base vetorial local pronta para RAG. Cobre desde páginas estáticas até SPAs com JavaScript, com estratégias de atualização incremental.

---

## O Pipeline Completo

```
Site / Documentação
        │
        ▼
  [ Crawler / Scraper ]
  crawl4ai · Firecrawl · trafilatura · sitemap.xml
        │
        ▼
  [ Limpeza e normalização ]
  Remove nav, rodapé, duplicatas → Markdown limpo
        │
        ▼
  [ Chunking ]
  RecursiveCharacter · Sentence · Semantic
        │
        ▼
  [ Embedding ]
  text-embedding-3-small · BGE · Nomic
        │
        ▼
  [ Vector Store local ]
  Chroma · FAISS · Qdrant
        │
        ▼
  [ RAG ]
  LlamaIndex · LangChain · custom
```

---

## Ferramentas de Crawling

| Ferramenta | Tipo | Suporte a JS | Saída | Ideal para |
|---|---|---|---|---|
| **crawl4ai** | Open source, async | Sim (Playwright) | Markdown limpo | Docs, portais, SPAs — principal recomendação |
| **Firecrawl** | SaaS + self-host | Sim | Markdown | Rapidez sem setup; plano free generoso |
| **trafilatura** | Open source | Não | Texto/HTML | Artigos e blogs — extrai só o corpo da página |
| **BeautifulSoup + requests** | Open source | Não | HTML → custom | Sites estáticos simples |
| **Scrapy** | Open source | Não | custom | Crawlers complexos com pipelines customizadas |
| **sitemap.xml** | Padrão web | — | Lista de URLs | Ponto de entrada universal para qualquer ferramenta |

---

## 1. crawl4ai — Recomendado para a Maioria dos Casos

`crawl4ai` é assíncrono, renderiza JavaScript via Playwright e entrega o conteúdo em **Markdown limpo**, removendo navegação, rodapés e anúncios automaticamente.

### Instalação

```bash
pip install crawl4ai
crawl4ai-setup   # baixa Playwright e os browsers necessários
```

### Crawl de uma única página

```python
import asyncio
from crawl4ai import AsyncWebCrawler

async def extrair_pagina(url: str) -> str:
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(url=url)
        return result.markdown  # conteúdo limpo em Markdown

markdown = asyncio.run(extrair_pagina("https://docs.exemplo.com/introducao"))
print(markdown[:500])
```

### Crawl recursivo de toda uma documentação

```python
import asyncio
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
from crawl4ai.deep_crawling import BFSDeepCrawlStrategy

async def crawl_docs(base_url: str, max_paginas: int = 200):
    config = CrawlerRunConfig(
        deep_crawl_strategy=BFSDeepCrawlStrategy(
            max_depth=3,
            max_pages=max_paginas,
            url_pattern=base_url   # restringe ao mesmo domínio/subpath
        ),
        exclude_external_links=True,
    )
    async with AsyncWebCrawler() as crawler:
        results = await crawler.arun(url=base_url, config=config)
        return [
            {"url": r.url, "markdown": r.markdown, "title": r.metadata.get("title")}
            for r in results if r.success
        ]

paginas = asyncio.run(crawl_docs("https://docs.exemplo.com/"))
print(f"{len(paginas)} páginas extraídas")
```

### Indexar no Chroma (RAG local)

```python
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain_core.documents import Document

def indexar_paginas(paginas: list[dict], persist_dir: str = "./chroma_db"):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=100,
        separators=["\n## ", "\n### ", "\n\n", "\n", " "]
    )
    docs = []
    for p in paginas:
        for chunk in splitter.split_text(p["markdown"]):
            docs.append(Document(
                page_content=chunk,
                metadata={"url": p["url"], "title": p.get("title", "")}
            ))

    print(f"Indexando {len(docs)} chunks...")
    return Chroma.from_documents(
        documents=docs,
        embedding=OpenAIEmbeddings(model="text-embedding-3-small"),
        persist_directory=persist_dir
    )

vs = indexar_paginas(paginas)
```

### Consultar a base

```python
vectorstore = Chroma(
    persist_directory="./chroma_db",
    embedding_function=OpenAIEmbeddings(model="text-embedding-3-small")
)
retriever = vectorstore.as_retriever(search_kwargs={"k": 5})
docs = retriever.invoke("como configurar autenticação?")

for d in docs:
    print(d.metadata["url"])
    print(d.page_content[:200])
    print("---")
```

---

## 2. Firecrawl — Zero Setup

Se você não quer gerenciar browsers localmente, o Firecrawl oferece uma API simples (plano free: 500 créditos/mês). Para self-hosting, há imagem Docker oficial: `ghcr.io/mendableai/firecrawl`.

```python
from firecrawl import FirecrawlApp

app = FirecrawlApp(api_key="fc-SUA_CHAVE")

resultado = app.crawl_url(
    "https://docs.exemplo.com",
    params={
        "limit": 100,
        "scrapeOptions": {"formats": ["markdown"]},
        "includePaths": ["/docs/*"],   # restringe ao subpath de docs
        "excludePaths": ["/blog/*"]
    }
)

paginas = resultado["data"]  # lista de {url, markdown, metadata}
print(f"{len(paginas)} páginas obtidas via Firecrawl")
```

---

## 3. Via sitemap.xml — Abordagem Universal

Quase todo site de documentação tem um `sitemap.xml`. Usar o sitemap como ponto de entrada garante cobertura completa sem crawl cego.

```python
import httpx
from xml.etree import ElementTree
import asyncio
from crawl4ai import AsyncWebCrawler

def extrair_urls_sitemap(sitemap_url: str) -> list[str]:
    resp = httpx.get(sitemap_url, follow_redirects=True)
    root = ElementTree.fromstring(resp.text)
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}

    # Suporte a sitemap index (sitemap de sitemaps)
    sitemaps_filhos = root.findall("sm:sitemap/sm:loc", ns)
    if sitemaps_filhos:
        urls = []
        for s in sitemaps_filhos:
            urls.extend(extrair_urls_sitemap(s.text.strip()))
        return urls

    return [loc.text.strip() for loc in root.findall("sm:url/sm:loc", ns)]


async def crawl_via_sitemap(sitemap_url: str):
    urls = extrair_urls_sitemap(sitemap_url)
    print(f"{len(urls)} URLs encontradas no sitemap")

    async with AsyncWebCrawler() as crawler:
        results = await crawler.arun_many(urls=urls[:100])  # limite de segurança
        return [
            {"url": r.url, "markdown": r.markdown}
            for r in results if r.success and len(r.markdown) > 100
        ]

paginas = asyncio.run(crawl_via_sitemap("https://docs.exemplo.com/sitemap.xml"))
```

---

## 4. Sites com JavaScript (SPAs)

Frameworks como React, Vue e Next.js renderizam o conteúdo no browser. Ferramentas sem Playwright retornam HTML vazio nesses casos. `crawl4ai` resolve isso nativamente — mas para controle fino:

```python
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig

run_cfg = CrawlerRunConfig(
    wait_for="css:.doc-content",                           # aguarda seletor CSS aparecer
    js_code="window.scrollTo(0, document.body.scrollHeight)",  # dispara lazy load
    delay_before_return_html=2.0                           # espera JS terminar de renderizar
)

async with AsyncWebCrawler() as crawler:
    result = await crawler.arun(
        url="https://spa-docs.exemplo.com/page",
        config=run_cfg
    )
```

---

## Desafios e Como Contorná-los

| Desafio | Sintoma | Solução |
|---|---|---|
| **Conteúdo duplicado** | Nav/rodapé repetidos em todos os chunks | `crawl4ai` filtra automaticamente; ou use `css_selector` para extrair só o `<main>` |
| **Rate limiting** | 429 / bloqueio de IP | `asyncio.sleep` entre requests; `Semaphore` para limitar concorrência |
| **robots.txt restritivo** | Site proíbe crawling | Respeite o arquivo; use RSS/API oficial ou contate o mantenedor |
| **Login obrigatório** | Redirect de autenticação | Passe cookies via `BrowserConfig(cookies=[...])` no crawl4ai |
| **PDFs embutidos** | Docs em PDF dentro do site | Extraia URLs `.pdf` separadamente com `pypdf` ou `pdfplumber` |
| **Chunks sem contexto** | "Clique aqui" sem referência | Adicione `metadata["url"]` e `metadata["title"]` em cada chunk |
| **Páginas stub** | Conteúdo muito curto / redirects | Filtre com `len(r.markdown) > 100` |

---

## Manter a Base Atualizada

Uma vez indexado, o site vai mudar. Estratégia de atualização incremental com detecção de mudança por hash:

```python
import hashlib
import json
from pathlib import Path

CACHE_FILE = Path("./cache_hashes.json")

def hash_conteudo(texto: str) -> str:
    return hashlib.sha256(texto.encode()).hexdigest()

def carregar_cache() -> dict:
    if CACHE_FILE.exists():
        return json.loads(CACHE_FILE.read_text())
    return {}

def salvar_cache(cache: dict):
    CACHE_FILE.write_text(json.dumps(cache, indent=2))

def paginas_modificadas(paginas_novas: list[dict], cache: dict) -> list[dict]:
    """Retorna apenas páginas cujo conteúdo mudou desde o último crawl."""
    modificadas = []
    for p in paginas_novas:
        novo_hash = hash_conteudo(p["markdown"])
        if cache.get(p["url"]) != novo_hash:
            p["_hash"] = novo_hash
            modificadas.append(p)
    return modificadas


# Script de atualização
cache = carregar_cache()
todas_paginas = asyncio.run(crawl_via_sitemap("https://docs.exemplo.com/sitemap.xml"))
novas_ou_modificadas = paginas_modificadas(todas_paginas, cache)

if novas_ou_modificadas:
    vectorstore = Chroma(persist_directory="./chroma_db", ...)
    for p in novas_ou_modificadas:
        vectorstore.delete(where={"url": p["url"]})  # remove versão antiga
    indexar_paginas(novas_ou_modificadas)             # reindexar versão nova
    novo_cache = {p["url"]: p["_hash"] for p in todas_paginas}
    salvar_cache(novo_cache)
    print(f"{len(novas_ou_modificadas)} páginas atualizadas")
else:
    print("Nenhuma mudança detectada.")
```

### Agendamento com cron

```bash
# Atualizar a base todo dia às 2h da manhã
0 2 * * * cd /app && python scripts/atualizar_base.py >> logs/crawl.log 2>&1
```

---

## Stack de Referência

**Com API OpenAI:**
```
crawl4ai
  → RecursiveCharacterTextSplitter (chunk_size=800, overlap=100)
  → text-embedding-3-small (OpenAI)
  → Chroma (./chroma_db)
  → LangChain RetrievalQA
```

**100% local, sem APIs pagas:**
```
crawl4ai
  → RecursiveCharacterTextSplitter
  → nomic-embed-text via Ollama
  → Chroma (./chroma_db)
  → llama3 via Ollama
```

---

## Leituras relacionadas

- [02-chunking/02-estrategias.md](../02-chunking/02-estrategias.md) — como dividir o Markdown extraído
- [03-bancos-vetoriais/03-quando-usar-cada-um.md](../03-bancos-vetoriais/03-quando-usar-cada-um.md) — Chroma vs FAISS vs Qdrant para uso local
- [07-deployment/01-local/01-python-venv.md](../07-deployment/01-local/01-python-venv.md) — rodar tudo localmente sem Docker
- [07-deployment/01-local/02-ollama-local.md](../07-deployment/01-local/02-ollama-local.md) — embedding e LLM 100% local com Ollama
- [01-chatbot-documentos.md](01-chatbot-documentos.md) — usar a base indexada num chatbot
