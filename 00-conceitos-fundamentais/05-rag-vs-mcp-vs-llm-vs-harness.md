# LLM Puro vs RAG vs MCP vs Skills vs Agents vs APM vs Harness — Guia de Decisão

> Este documento compara sete paradigmas e camadas de uso de modelos de linguagem. O objetivo não é escolher um "vencedor", mas entender quando cada abordagem é a escolha certa — e como elas se complementam.

---

## Visão Rápida

| Dimensão | LLM Puro | RAG | MCP | Skills | Agents | APM | Harness |
|---|---|---|---|---|---|---|---|
| **O que é** | Modelo sem extensões | LLM + busca em base de dados | Protocolo padronizado para conectar LLM a ferramentas e dados | Unidades atômicas de capacidade invocáveis pelo LLM | Sistema autônomo que planeja e executa tarefas de múltiplos passos | Monitoramento de performance de LLMs em produção | Framework de avaliação de qualidade de LLMs |
| **Camada** | Fundação | Conhecimento | Integração | Capacidade | Orquestração | Operações | Qualidade |
| **Principal ganho** | Simplicidade | Conhecimento atualizado | Integração padronizada | Reuso e composição de funções | Autonomia e raciocínio multi-etapa | Visibilidade de custo, latência e erros | Confiança mensurável |
| **Principal custo** | Alucinação, desatualização | Latência, infra de retrieval | Curva dos servidores MCP | Coordenação e descoberta de skills | Imprevisibilidade, debugging difícil | Custo de setup de telemetria | Custo de montar ground-truth |
| **Substitui os outros?** | Não | Não | Não | Não | Não | Não — é transversal | Não — é transversal |

---

## 1. LLM Puro

### O que é

Um LLM (Large Language Model) usado diretamente, sem camadas de recuperação ou integração com sistemas externos. Toda a "inteligência" vem dos pesos do modelo adquiridos durante o treinamento.

**Exemplos:** GPT-4o direto via API, Claude Sonnet sem ferramentas, Llama 3 via Ollama.

### Quando usar

- Tarefas de geração de texto que não dependem de dados recentes (redação, resumo, tradução, código)
- Protótipos iniciais onde a infraestrutura adicional seria prematura
- Domínios onde o LLM já foi treinado com dados suficientes (programação, matemática geral, inglês)
- Orçamento e latência são restrições rígidas

### Limitações

- **Cutoff de conhecimento:** não sabe o que aconteceu depois do treinamento
- **Alucinação factual:** inventa fatos com confiança quando não sabe
- **Sem acesso a dados privados:** não conhece sua documentação interna
- **Contexto limitado:** janelas de 128k–1M tokens são grandes, mas têm custo e degradação de atenção

### Exemplo de uso

```python
# LLM puro — sem retrieval, sem ferramentas
from openai import OpenAI

client = OpenAI()
response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "O que é HNSW?"}]
)
# Responde com o que aprendeu no treinamento — pode estar desatualizado
```

---

## 2. RAG (Retrieval-Augmented Generation)

### O que é

RAG combina um LLM com um sistema de recuperação de informação. Antes de gerar a resposta, o sistema busca os trechos mais relevantes de uma base de dados externa e os injeta no contexto do modelo.

**Pipeline:** Pergunta → Embedding → Busca vetorial → Recuperação de chunks → Augmentation → LLM → Resposta

**Referência:** Lewis et al., 2020 — *"Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks"*

### Quando usar

- Base de conhecimento proprietária (docs internos, PDFs, wikis)
- Dados que mudam frequentemente (preços, legislação, normas, tickets de suporte)
- Necessidade de citação de fontes e rastreabilidade
- Domínios muito especializados onde o LLM tem cobertura fraca

### Limitações

- Adiciona latência (retrieval + reranking)
- Qualidade depende fortemente do chunking e da qualidade dos embeddings
- "Garbage in, garbage out" — se os documentos forem ruins, as respostas serão ruins
- Custo de infraestrutura: banco vetorial, embedding model, pipeline de ingestão

### Quando RAG **não resolve**

| Situação | Problema real | Solução certa |
|---|---|---|
| O modelo responde errado mesmo com o contexto certo | Comportamento do LLM | Fine-tuning ou prompt engineering |
| A base tem menos de 30 docs e cabem no contexto | Complexidade desnecessária | Context stuffing |
| Precisa executar ações (criar arquivo, chamar API) | RAG é só leitura | MCP ou Function Calling |

---

## 3. MCP (Model Context Protocol)

### O que é

MCP é um **protocolo aberto criado pela Anthropic (2024)** que padroniza como LLMs se conectam a ferramentas, APIs e fontes de dados externas. É análogo ao que o LSP (Language Server Protocol) fez para editores de código: define uma interface universal que qualquer cliente (LLM host) pode usar para se comunicar com qualquer servidor (fonte de dados ou ferramenta).

**Site oficial:** [modelcontextprotocol.io](https://modelcontextprotocol.io)

```
┌─────────────────────────────────────────────────┐
│                  MCP Host                        │
│  (Claude Desktop, VS Code Copilot, seu app)      │
└──────────────────┬──────────────────────────────┘
                   │ MCP Protocol (JSON-RPC 2.0)
       ┌───────────┼───────────┐
       ▼           ▼           ▼
  ┌─────────┐ ┌─────────┐ ┌─────────┐
  │ MCP     │ │ MCP     │ │ MCP     │
  │ Server  │ │ Server  │ │ Server  │
  │ (GitHub)│ │(Postgres│ │(Slack)  │
  └─────────┘ └─────────┘ └─────────┘
```

### Primitivas do MCP

| Primitiva | Descrição | Exemplo |
|---|---|---|
| **Tools** | Funções que o LLM pode chamar | `create_issue`, `run_query`, `send_message` |
| **Resources** | Dados que o LLM pode ler | Conteúdo de arquivo, linha de banco, email |
| **Prompts** | Templates reutilizáveis expostos pelo servidor | `/review-pr`, `/summarize-doc` |
| **Sampling** | Servidor pede ao LLM para completar algo | Geração intermediária controlada |

### RAG vs MCP — qual a diferença real?

Esta é a confusão mais comum. A distinção fundamental:

| | RAG | MCP |
|---|---|---|
| **Paradigma** | Busca e injeção de contexto | Chamada de ferramentas e integração de sistemas |
| **Direção do dado** | Dados → LLM (leitura) | LLM → Sistema → LLM (leitura + escrita + execução) |
| **Padronização** | Não há padrão único; cada framework tem sua interface | Protocolo aberto e universal |
| **Execução de ações** | Não (só recupera) | Sim (cria, deleta, envia, executa) |
| **Latência** | Retrieval + embedding (~100–500ms) | Depende da ferramenta; pode ser sub-50ms ou segundos |
| **Onde fica o RAG** | Pode ser **um servidor MCP** | MCP é a camada de transporte; RAG pode rodar dentro dela |

**Em outras palavras:** RAG é uma técnica. MCP é um protocolo. Um servidor MCP pode implementar RAG internamente.

```
# MCP com RAG embutido — as camadas não se excluem

LLM Host (Claude) 
    → chama Tool "search_docs" via MCP
        → MCP Server recebe a chamada
            → executa RAG internamente (embedding + vector search)
            → retorna chunks relevantes como Resource
    → LLM usa os chunks para gerar resposta
```

### Quando usar MCP

- Integração com sistemas externos (GitHub, Jira, banco de dados, APIs REST)
- Você quer que o LLM **execute ações**, não apenas consulte
- Equipe de múltiplos produtos: MCP permite que cada time exponha seus dados sem reescrever integrações
- Uso com Claude Desktop, VS Code Copilot, Cursor ou qualquer host com suporte nativo a MCP

### Quando MCP **não substitui RAG**

- Busca semântica em grande volume de texto não estruturado (PDFs, wikis, emails)
- Necessidade de rankeamento por relevância semântica (não só busca exata)
- Casos onde o overhead de um servidor MCP dedicado não se justifica

---

## 4. Harness (LLM Evaluation Harness)

### O que é

Um **harness de avaliação** é um framework que mede de forma sistemática e reproduzível o desempenho de LLMs e pipelines RAG. O mais conhecido é o `lm-evaluation-harness` da EleutherAI, mas o conceito se aplica a qualquer setup de avaliação estruturada.

No contexto de RAG, os harnesses mais relevantes são:

| Ferramenta | Foco | Observações |
|---|---|---|
| **RAGAS** | Avaliação de pipelines RAG | Métricas: Faithfulness, Answer Relevancy, Context Recall |
| **lm-evaluation-harness** (EleutherAI) | Benchmarks de LLMs base | ARC, HellaSwag, MMLU, TruthfulQA |
| **LangSmith** | Observabilidade e testes de LangChain apps | Traces, datasets, experimentos A/B |
| **Weights & Biases / Weave** | MLOps + avaliação de LLMs | Logging, versioning, avaliação humana |
| **DeepEval** | Framework de unit tests para LLMs | Integra com pytest, CI/CD |
| **Promptfoo** | Testes de prompts e modelos | YAML-based, útil para comparar modelos |

### Por que Harness é diferente dos outros

LLM, RAG e MCP são **arquiteturas de sistema**. Um Harness é uma **camada de qualidade** que se aplica **sobre** qualquer uma delas.

```
┌─────────────────────────────────────────────────┐
│              Harness de Avaliação                │
│  (RAGAS, LangSmith, DeepEval, Promptfoo)         │
│                                                   │
│  Avalia → LLM Puro                               │
│  Avalia → Pipeline RAG                           │
│  Avalia → Agente com MCP                         │
└─────────────────────────────────────────────────┘
```

### Quando você precisa de um Harness

- Antes de ir para produção com qualquer LLM/RAG
- Quando há múltiplos modelos ou estratégias sendo comparadas (qual chunking é melhor? qual embedding model?)
- Quando métricas de negócio precisam ser rastreadas ao longo do tempo (regressão de qualidade)
- Times com SLA de qualidade: o harness vira parte do CI/CD

### Sem harness, os riscos são

- Não saber se uma mudança de prompt melhorou ou piorou a qualidade
- Detectar regressões apenas quando usuários reclamam
- Não ter dados para justificar troca de modelo ou estratégia

### Exemplo mínimo com RAGAS

```python
from ragas import evaluate
from ragas.metrics import faithfulness, answer_relevancy, context_recall
from datasets import Dataset

data = {
    "question": ["O que é HNSW?"],
    "answer": ["HNSW é um algoritmo de busca aproximada..."],
    "contexts": [["HNSW (Hierarchical Navigable Small World)..."]],
    "ground_truth": ["HNSW é um grafo hierárquico para busca ANN..."]
}

dataset = Dataset.from_dict(data)
result = evaluate(dataset, metrics=[faithfulness, answer_relevancy, context_recall])
print(result)
# {'faithfulness': 0.92, 'answer_relevancy': 0.88, 'context_recall': 0.95}
```

---

## 5. Skills (Habilidades / Plugins)

### O que é

Uma **skill** (ou plugin, dependendo do framework) é uma **unidade atômica e reutilizável de capacidade** que um LLM ou agente pode invocar. Popularizado pelo **Microsoft Semantic Kernel**, o conceito representa funções de domínio com nome, descrição e assinatura bem definidos — que o LLM descobre e usa por seleção semântica.

No GitHub Copilot, skills são arquivos `SKILL.md` que instruem o modelo sobre como executar tarefas específicas. No Semantic Kernel, são `KernelFunction` decoradas. No LangChain, aparecem como "tools" com descrição textual.

### Anatomia de uma Skill

```python
# Semantic Kernel — exemplo de skill de domínio
import semantic_kernel as sk
from semantic_kernel.functions import kernel_function

class DocumentoSkill:
    @kernel_function(
        name="resumir_contrato",
        description="Resume um contrato jurídico extraindo partes, obrigações e datas"
    )
    def resumir_contrato(self, texto: str) -> str:
        # lógica local — pode chamar LLM internamente, acessar DB, etc.
        ...

    @kernel_function(
        name="extrair_clausulas_risco",
        description="Identifica cláusulas de risco em um contrato e retorna lista com severidade"
    )
    def extrair_clausulas_risco(self, texto: str) -> list[dict]:
        ...
```

### Skills vs MCP Tools — diferença prática

| | Skills | MCP Tools |
|---|---|---|
| **Onde roda** | In-process (mesmo processo da aplicação) | Out-of-process (servidor separado) |
| **Protocolo** | Chamada de função local | JSON-RPC 2.0 sobre stdio/SSE/HTTP |
| **Descoberta** | Registro no Kernel / orchestrator local | Listagem via `tools/list` do servidor MCP |
| **Latência** | Sub-milissegundo | Depende do transporte (ms a segundos) |
| **Reuso entre apps** | Difícil sem compartilhamento de código | Nativo — qualquer host MCP usa o mesmo servidor |
| **Ideal para** | Funções de negócio locais e reutilizáveis | Integração com sistemas externos |

### Quando usar Skills

- Funções de domínio que se repetem em múltiplos fluxos (ex.: validar CPF, formatar moeda, extrair entidades)
- Equipe usa Semantic Kernel ou ambiente Microsoft (Azure AI, Copilot Studio)
- Você quer que o LLM **descubra automaticamente** qual função chamar com base na intenção do usuário
- Skills compõem a "caixa de ferramentas" de um agente

---

## 6. Agents (Agentes de IA)

### O que é

Um **agente de IA** é um sistema que usa um LLM como "cérebro" para **planejar, raciocinar e executar** tarefas de múltiplos passos de forma autônoma. Diferente de um pipeline fixo (RAG, MCP), um agente decide dinamicamente quais ferramentas usar, em que ordem, e quando parar.

**Componentes de um agente:**

```
┌───────────────────────────────────────────┐
│               Agente de IA                │
│                                           │
│  ┌─────────┐   ┌──────────┐   ┌────────┐ │
│  │Percepção│──▶│Raciocínio│──▶│  Ação  │ │
│  │(input,  │   │ (LLM +   │   │(Skills,│ │
│  │ memória)│   │  ReAct)  │   │ MCP,   │ │
│  └─────────┘   └──────────┘   │ RAG)   │ │
│       ▲                       └────┬───┘ │
│       └───────── Observação ───────┘     │
└───────────────────────────────────────────┘
```

### Padrões de raciocínio

| Padrão | Descrição | Framework |
|---|---|---|
| **ReAct** | Reason + Act em loop: pensa → age → observa → repete | LangChain, LlamaIndex |
| **Plan-and-Execute** | Cria plano completo antes de agir; executa etapas | LangGraph |
| **Multi-Agent (Supervisor)** | Agente orquestrador delega subtarefas a agentes especializados | AutoGen, CrewAI |
| **Reflexion** | O agente critica suas próprias saídas e itera | LangGraph, custom |

### Frameworks de Agents

| Framework | Linguagem | Destaque |
|---|---|---|
| **LangGraph** | Python / JS | Grafos de estado, controle fino do loop, produção-ready |
| **AutoGen** (Microsoft) | Python | Multi-agente com conversas entre agentes |
| **CrewAI** | Python | Metáfora de "equipe" com papéis e tarefas declarativas |
| **Agno** | Python | Leve, async-first, integra MCP nativamente |
| **OpenAI Assistants API** | REST | Managed — threads, file search, code interpreter |
| **AWS Bedrock Agents** | Managed | Integrado ao ecossistema AWS, action groups |

### Quando usar Agents

- Tarefa não pode ser resolvida em um único passo de prompt
- O caminho de execução depende dos resultados intermediários (branching condicional)
- Você precisa de um sistema que **pesquise, decida e aja** sem intervenção humana em cada etapa
- Casos: agente de suporte que busca docs, verifica pedido no ERP e abre ticket automaticamente

### Quando agents são a escolha **errada**

| Situação | Problema | Alternativa |
|---|---|---|
| Fluxo sempre segue os mesmos passos | Complexidade desnecessária | Pipeline fixo (RAG + MCP) |
| Latência é crítica (< 500ms) | Loop de raciocínio adiciona múltiplas chamadas ao LLM | LLM Puro ou RAG direto |
| Debugging e auditoria são mandatórios | Agentes são não-determinísticos | Workflow orquestrado com LangGraph + traces de APM |

---

## 7. APM (Application Performance Monitoring para LLMs)

### O que é

**APM de LLM** é a camada de **observabilidade em produção** para sistemas de IA. Enquanto o Harness avalia *qualidade* (o modelo respondeu certo?), o APM monitora *operações* (a resposta chegou rápida? custou quanto? quantos erros houve?).

É o equivalente do Datadog/New Relic para APIs tradicionais, adaptado para as métricas específicas de LLMs: tokens, latência por modelo, custo por sessão, taxas de falha de retrieval.

### Métricas monitoradas por um APM de LLM

| Categoria | Métricas | Por que importa |
|---|---|---|
| **Latência** | TTFT (Time to First Token), latência P50/P95/P99, tempo de retrieval | SLA e experiência do usuário |
| **Custo** | Tokens de entrada/saída por request, custo por sessão, custo por modelo | Orçamento e otimização |
| **Qualidade operacional** | Taxa de erro, rate limit hits, retries, fallbacks ativados | Confiabilidade |
| **Uso** | Requests por minuto, sessões ativas, distribuição de modelos | Capacity planning |
| **Segurança** | Detecção de PII em inputs/outputs, prompt injection attempts | Compliance |

### Ferramentas de APM para LLMs

| Ferramenta | Tipo | Destaque |
|---|---|---|
| **Langfuse** | Open source / cloud | Traces completos, datasets, avaliação, self-hostable |
| **Helicone** | SaaS | Proxy transparente — zero mudança de código |
| **Arize Phoenix** | Open source | Foco em ML observability + LLM traces (OpenTelemetry) |
| **Datadog LLM Observability** | SaaS (enterprise) | Integrado ao APM tradicional Datadog |
| **LangSmith** | SaaS | Observabilidade + avaliação (serve como APM e Harness) |
| **OpenLLMetry** | Open source | SDK OpenTelemetry para LLMs, exporta para qualquer backend |

### APM vs Harness — a distinção

```
Harness                         APM
────────                        ────
"A resposta foi correta?"       "A resposta chegou a tempo?"
Avaliação offline / CI          Monitoramento em tempo real
Ground-truth necessário         Sem ground-truth — métricas operacionais
Roda antes do deploy            Roda em produção continuamente
RAGAS, DeepEval, Promptfoo      Langfuse, Helicone, Datadog
```

### Integração mínima com Langfuse

```python
from langfuse.openai import openai  # drop-in replacement do SDK oficial

# Apenas trocando o import, todos os requests são trackeados
response = openai.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Resuma este contrato..."}],
    # Langfuse captura: latência, tokens, custo, model, user_id
)
# Dashboard automático: latência P95, custo/dia, erros por modelo
```

### Quando você precisa de APM

- Sistema com usuários reais em produção
- Custo de API é uma variável de negócio (budget por cliente, por tenant)
- Você tem SLA de latência e precisa detectar degradações imediatamente
- Auditoria e rastreabilidade de conversas (compliance, LGPD)

---

## Árvore de Decisão — Qual paradigma usar?

```
Você precisa que o modelo saiba de informações que ele não foi treinado?
├── NÃO → LLM Puro é suficiente
│         (geração, sumarização, código genérico, conversação)
│
└── SIM → O dado está em documentos não estruturados (PDFs, wikis, texto)?
          ├── SIM → Use RAG
          │         (embedding + vector search + chunking)
          │
          └── NÃO → O dado está em sistemas estruturados ou você precisa
                    executar ações (chamar API, criar registro, enviar mensagem)?
                    ├── SIM → Use MCP (ou Function Calling)
                    │         (ferramentas, integração com sistemas externos)
                    │
                    └── Você quer tanto busca em documentos quanto
                        ações em sistemas?
                        └── Combine RAG + MCP
                            (servidor MCP que implementa RAG internamente)

As ações que o LLM executa são chamadas repetidas de funções isoladas?
├── SIM → Organize como Skills
│         (Semantic Kernel, funções decoradas, plugins reutilizáveis)
│
└── NÃO → O sistema precisa planejar, decidir e executar múltiplos passos
          de forma autônoma?
          └── SIM → Use Agents
                    (LangGraph, AutoGen, CrewAI — com RAG e MCP como ferramentas)

Em paralelo, independente da arquitetura escolhida:
→ Sistema em produção com tráfego real?
  └── Adicione APM (Langfuse, Helicone, Datadog LLM) para latência, custo e erros
→ Você vai para produção ou precisa comparar alternativas de qualidade?
  └── Adicione Harness de avaliação (RAGAS, DeepEval, LangSmith)
```

---

## Como as sete camadas se combinam

O cenário mais robusto em produção empilha todas as camadas:

```
┌──────────────────────────────────────────────────────────┐
│              Harness (Avaliação de Qualidade)             │
│              RAGAS / LangSmith / DeepEval                 │
├──────────────────────────────────────────────────────────┤
│              APM (Observabilidade em Produção)            │
│         Langfuse / Helicone / Datadog LLM / Arize         │
├──────────────────────────────────────────────────────────┤
│                   Agents (Orquestração)                   │
│            LangGraph / AutoGen / CrewAI / Agno            │
├─────────────────────────┬────────────────────────────────┤
│    Skills / Plugins     │             MCP                 │
│ (funções locais, Kernel)│ (ferramentas remotas, protocolo)│
├──────────┬──────────────┴────────────────────────────────┤
│   RAG    │              LLM Base                         │
│(retrieval│   GPT-4o / Claude / Llama 3 / Gemini           │
│ + chunks)│                                               │
└──────────┴───────────────────────────────────────────────┘
```

### Exemplo de stack completo

| Camada | Tecnologia | Função |
|---|---|---|
| LLM | Claude 3.5 Sonnet | Geração de resposta |
| RAG | LlamaIndex + Qdrant | Busca em documentação interna |
| MCP | Servidor MCP custom | Acesso a Jira, GitHub, banco de dados |
| Skills | Semantic Kernel Plugins | Funções reutilizáveis de domínio (calcular, formatar, validar) |
| Agents | LangGraph | Orquestração do fluxo multi-etapa e uso de ferramentas |
| APM | Langfuse | Traces, custo por request, latência P95 em produção |
| Harness | RAGAS + DeepEval | Avaliação contínua de qualidade no CI/CD |

---

## Tabela de Decisão Final

| Cenário | Abordagem recomendada |
|---|---|
| Chatbot de FAQ sobre documentos PDF | RAG |
| Assistente que cria tickets no Jira | MCP (Tool: `create_issue`) |
| Gerador de código para linguagem bem documentada | LLM Puro |
| Assistente que busca docs **e** cria PRs | RAG + MCP |
| Copiloto com funções reutilizáveis de negócio | LLM + Skills (Semantic Kernel) |
| Agente que pesquisa, planeja e executa múltiplos passos | Agent (LangGraph / AutoGen) |
| Sistema em produção com custo e SLA de latência | LLM + APM (Langfuse, Helicone) |
| Comparar qual modelo/chunking responde melhor | Harness (RAGAS, Promptfoo) |
| Pipeline RAG em produção com SLA de qualidade | RAG + APM + Harness |
| Agente autônomo completo em produção | LLM + RAG + MCP + Skills + Agent + APM + Harness |

---

## Leituras relacionadas

- [01-o-que-e-rag.md](01-o-que-e-rag.md) — fundamentos do RAG
- [04-arvore-de-decisao.md](04-arvore-de-decisao.md) — árvore de decisão de estratégias RAG
- [05-tecnicas-avancadas/07-agentic-rag.md](../05-tecnicas-avancadas/07-agentic-rag.md) — RAG agêntico com MCP
- [06-avaliacao/01-metricas-ragas.md](../06-avaliacao/01-metricas-ragas.md) — métricas do Harness RAGAS
- [07-deployment/00-guia-de-escolha.md](../07-deployment/00-guia-de-escolha.md) — onde rodar seu stack completo
