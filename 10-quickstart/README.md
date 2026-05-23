# Quickstart — RAG Local em 5 Passos

> Projeto scaffold completo e executável. Clone, configure o `.env` e tenha um RAG rodando localmente em menos de 10 minutos.

---

## Estrutura

```
10-quickstart/
├── README.md
├── requirements.txt
├── .env.example        ← copie para .env e preencha
├── ingest.py           ← ingere URLs ou arquivos locais na base vetorial
├── query.py            ← CLI para consultar a base
└── api.py              ← API FastAPI com streaming (chatbot)
```

---

## Passo 1 — Ambiente Python

```bash
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate         # Windows

pip install -r requirements.txt
crawl4ai-setup                   # baixa Playwright (necessário para crawl web)
```

---

## Passo 2 — Variáveis de ambiente

```bash
cp .env.example .env
# edite .env e preencha OPENAI_API_KEY
```

> **Sem OpenAI?** Veja a seção [100% Local com Ollama](#100-local-com-ollama) no final.

---

## Passo 3 — Ingestão

### A partir de uma URL (site, documentação)

```bash
# Crawl recursivo de toda uma documentação
python ingest.py --url https://docs.exemplo.com/

# Página única
python ingest.py --url https://docs.exemplo.com/introducao --no-crawl
```

### A partir de arquivos locais

```bash
# PDFs, Markdown e TXT numa pasta
python ingest.py --dir ./meus-documentos/

# Arquivo único
python ingest.py --file ./manual.pdf
```

---

## Passo 4 — Consultar via CLI

```bash
python query.py "como faço para configurar autenticação?"
```

Saída:

```
Resposta:
  Para configurar autenticação, você deve...

Fontes:
  [1] https://docs.exemplo.com/autenticacao  (score: 0.91)
  [2] https://docs.exemplo.com/seguranca     (score: 0.87)
```

---

## Passo 5 — API com Chatbot (streaming)

```bash
uvicorn api:app --reload --port 8000
```

### Endpoint de chat

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "usuario-123",
    "message": "como faço para configurar autenticação?"
  }'
```

### Limpar histórico de uma sessão

```bash
curl -X DELETE http://localhost:8000/chat/usuario-123
```

---

## 100% Local com Ollama

Para rodar sem nenhuma API paga, instale o [Ollama](https://ollama.com) e:

```bash
ollama pull llama3
ollama pull nomic-embed-text
```

No `.env`, troque:

```env
EMBEDDING_PROVIDER=ollama
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_EMBED_MODEL=nomic-embed-text
OLLAMA_LLM_MODEL=llama3
```

Os scripts detectam o provider automaticamente via variáveis de ambiente.

---

## Ajustes comuns

| O que mudar | Onde | Variável / parâmetro |
|---|---|---|
| Tamanho do chunk | `.env` | `CHUNK_SIZE` (padrão: 800) |
| Overlap entre chunks | `.env` | `CHUNK_OVERLAP` (padrão: 100) |
| Número de chunks recuperados | `.env` | `RETRIEVER_K` (padrão: 5) |
| Diretório do Chroma | `.env` | `CHROMA_DIR` (padrão: `./chroma_db`) |
| Modelo de embedding | `.env` | `OPENAI_EMBED_MODEL` |
| Modelo de LLM | `.env` | `OPENAI_LLM_MODEL` |

---

## Próximos passos

Depois de validar o quickstart, consulte os módulos do repositório para evoluir:

- **Melhorar retrieval** → [05-tecnicas-avancadas/01-hybrid-search.md](../05-tecnicas-avancadas/01-hybrid-search.md)
- **Avaliar qualidade** → [06-avaliacao/02-como-avaliar.md](../06-avaliacao/02-como-avaliar.md)
- **Colocar em produção** → [07-deployment/00-guia-de-escolha.md](../07-deployment/00-guia-de-escolha.md)
- **Adicionar segurança** → [08-seguranca/02-boas-praticas.md](../08-seguranca/02-boas-praticas.md)
