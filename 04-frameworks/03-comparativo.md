# Comparativo de Frameworks

> LlamaIndex vs. LangChain vs. Dify — quando usar cada um e como combiná-los.

---

## Comparativo direto

| Critério | LlamaIndex | LangChain | Dify.ai |
|---|---|---|---|
| **Foco principal** | RAG e indexação de dados | Chains, agentes e integrações | Orquestração visual low-code |
| **Abstração central** | Nodes, Index, Query Engine | Chain, Retriever, Agent | Workflow visual (drag-and-drop) |
| **Curva de aprendizado** | Média | Média-alta | Baixa |
| **RAG avançado** | ✅ Excelente (nativo) | ✅ Bom (mais código) | ✅ Bom (visual) |
| **Agentes com ferramentas** | ⚠️ Básico | ✅ Excelente | ✅ Bom |
| **Integrações externas** | ⚠️ Razoável | ✅ Excelente (200+) | ✅ Bom (plugins) |
| **Customização profunda** | ✅ Sim | ✅ Sim | ⚠️ Limitado |
| **Deploy via código** | ✅ Python | ✅ Python | ✅ API + Docker |
| **Observabilidade** | LlamaTrace, Arize | LangSmith | Nativo no dashboard |
| **Licença** | MIT | MIT | Apache 2.0 / Enterprise |
| **Ideal para** | Times técnicos, RAG complexo | Times técnicos, agentes | Times mistos, prototipação rápida |

---

## Quando escolher LlamaIndex

**Use LlamaIndex quando:**
- O caso de uso é principalmente **retrieval e RAG** — ingestão, indexação, query sobre documentos
- Precisa de **chunking hierárquico** (Parent-Child, Sentence Window) sem código extra
- Vai usar **Sub-Question Query Engine** para perguntas complexas
- Trabalha com **múltiplos tipos de índice** (Vector, Summary, Knowledge Graph, Document Summary)
- A base de conhecimento é o coração do sistema

**Exemplo de casos:**
- Chatbot sobre base de documentos (PDFs, wikis, Notion)
- Sistema de Q&A jurídico, médico, técnico
- Ferramenta de pesquisa interna em grandes repositórios

---

## Quando escolher LangChain

**Use LangChain quando:**
- O sistema precisa **orquestrar múltiplas ferramentas** além do retrieval (APIs, calculadoras, código)
- Vai construir **agentes autônomos** com decisão de quais ferramentas usar
- Precisa de **integrações com muitos providers** diferentes (30+ LLMs, múltiplos vector stores)
- O pipeline vai além do RAG: classificação + retrieval + geração + validação + ação
- Usa **LangSmith** para observabilidade e avaliação

**Exemplo de casos:**
- Agente de atendimento que consulta docs + verifica estoque + abre ticket
- Pipeline de processamento de documentos com extração, classificação e armazenamento
- Chatbot que usa RAG + busca na web + acesso a banco de dados

---

## Quando escolher Dify.ai

**Use Dify quando:**
- O time inclui **pessoas não-técnicas** que precisam criar ou modificar fluxos
- Quer um **MVP funcional em horas**, não dias
- Precisa de uma **interface de gerenciamento** de knowledge bases sem código
- Quer **comparar modelos** visualmente (A/B test de LLMs no mesmo pipeline)
- Usa como camada de orquestração e chama seu código por API

**Como Dify funciona:**
1. Interface visual de arrastar e soltar para montar o pipeline
2. Knowledge Base embutido (upload de PDFs → chunking → indexação automática)
3. Deploy como API ou chat widget
4. Observabilidade e logs nativos no dashboard

**Instalação self-hosted (Docker):**
```bash
git clone https://github.com/langgenius/dify.git
cd dify/docker
cp .env.example .env
docker compose up -d
# Acesse: http://localhost
```

**Limitações do Dify:**
- Customização profunda requer code nodes ou chamadas de API externas
- Lógica complexa de negócio é mais difícil de expressar visualmente
- Dependência de infraestrutura Dify para rodar

---

## Combinando frameworks

Não é necessário escolher apenas um. Combinações comuns:

### LlamaIndex para RAG + LangChain para agentes

```python
# LlamaIndex indexa e expõe o index como tool
from llama_index.core import VectorStoreIndex
from llama_index.core.tools import QueryEngineTool

index = VectorStoreIndex.from_documents(docs)
rag_tool = QueryEngineTool.from_defaults(
    query_engine=index.as_query_engine(),
    name="base_conhecimento",
    description="Contém os documentos internos da empresa"
)

# LangChain orquestra o agente com essa tool
from langchain.agents import create_openai_tools_agent
# ... agente usa a tool acima
```

### Dify para UX + LangChain/LlamaIndex para lógica

Dify expõe o pipeline como API REST. Seu backend Python (LangChain/LlamaIndex) pode ser chamado como um HTTP tool dentro do Dify.

---

## Resumo da escolha

```
Precisa principalmente de RAG sobre documentos?
├── SIM → LlamaIndex
└── NÃO — agentes + ferramentas + integrações?
    ├── SIM → LangChain
    └── Time misto ou MVP rápido?
        └── Dify.ai (pode integrar LangChain/LlamaIndex por baixo)
```

---

## Leitura seguinte

- [01 Hybrid Search](../05-tecnicas-avancadas/01-hybrid-search.md)
- [07-deployment / Guia de escolha](../07-deployment/00-guia-de-escolha.md)
