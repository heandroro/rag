# Agentic RAG

> RAG com agentes: o sistema decide iterativamente quais ferramentas usar, quando buscar, e como compor a resposta.

---

## De RAG passivo a RAG ativo

**RAG clássico:** query → retrieval → augment → generate. Linear, sem feedback.

**Agentic RAG:** o LLM age como um agente que pode:
- Decidir se precisa buscar ou se já sabe a resposta
- Escolher entre múltiplas ferramentas (diferentes índices, busca na web, calculadoras)
- Refinar queries com base em resultados parciais
- Fazer múltiplas buscas iterativas até ter confiança suficiente
- Usar a saída de uma busca como entrada de outra

---

## Padrões de Agentic RAG

### Padrão 1: ReAct (Reasoning + Acting)

O LLM alterna entre raciocinar (Thought), agir (Action) e observar (Observation):

```
Pergunta: "Qual empresa tem maior receita entre XYZ Corp e ABC Inc em 2023,
           e qual é a diferença em percentual?"

Thought: Preciso buscar a receita de XYZ Corp em 2023
Action: search("XYZ Corp receita 2023")
Observation: "XYZ Corp reportou receita de R$ 2,3 bilhões em 2023..."

Thought: Agora preciso da receita de ABC Inc
Action: search("ABC Inc receita 2023")
Observation: "ABC Inc atingiu receita de R$ 1,8 bilhões em 2023..."

Thought: Tenho os dois valores. XYZ = 2.3bi, ABC = 1.8bi. Diferença = (2.3-1.8)/1.8 = 27.8%
Action: calculator("(2.3 - 1.8) / 1.8 * 100")
Observation: 27.78

Thought: Tenho tudo. Posso responder.
Answer: XYZ Corp (R$ 2,3 bi) superou ABC Inc (R$ 1,8 bi) em 27,8%.
```

### Padrão 2: RAG com reflexão (Self-RAG)

O agente avalia a qualidade dos resultados antes de responder:

```
1. Recupera chunks
2. Avalia: "Os chunks recuperados são suficientes para responder?"
   - SIM → gera resposta
   - NÃO → reformula a query e busca novamente (até N tentativas)
3. Avalia a resposta gerada: "A resposta é fiel aos chunks?"
   - SIM → retorna
   - NÃO → ajusta e tenta de novo
```

### Padrão 3: Multi-agent RAG

Agentes especializados colaboram:

```
Agente Orquestrador
  ├── Agente de Busca (RAG sobre documentos internos)
  ├── Agente de Web Search
  ├── Agente de Análise de Dados (acesso a banco SQL)
  └── Agente de Síntese (junta respostas dos outros)
```

---

## Implementação com LangChain (ReAct Agent + RAG tool)

```python
from langchain.agents import AgentExecutor, create_react_agent
from langchain.tools.retriever import create_retriever_tool
from langchain_core.prompts import hub
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(model="gpt-4o", temperature=0)

# Tool de RAG
retriever_tool = create_retriever_tool(
    vectorstore.as_retriever(search_kwargs={"k": 5}),
    name="buscar_documentos",
    description="Busca informações nos documentos da empresa. Use para perguntas sobre "
                "políticas, procedimentos, contratos e dados internos."
)

# Tool adicional (calculadora, API externa, etc.)
from langchain.tools import Tool

def calcular(expressao: str) -> str:
    try:
        return str(eval(expressao))
    except Exception as e:
        return f"Erro: {e}"

calculadora_tool = Tool(
    name="calculadora",
    func=calcular,
    description="Calcula expressões matemáticas simples. Input: expressão como '(2.3 - 1.8) / 1.8 * 100'"
)

tools = [retriever_tool, calculadora_tool]

# Prompt ReAct padrão do LangChain Hub
prompt = hub.pull("hwchase17/react")

agent = create_react_agent(llm=llm, tools=tools, prompt=prompt)
agent_executor = AgentExecutor(
    agent=agent,
    tools=tools,
    verbose=True,
    max_iterations=5,
    handle_parsing_errors=True
)

response = agent_executor.invoke({
    "input": "Qual é a taxa de juros do contrato de financiamento 2024? "
             "Se o capital é de R$ 100.000, qual é o valor dos juros no primeiro ano?"
})
```

---

## Implementação com LlamaIndex (ReActAgent)

```python
from llama_index.core.agent import ReActAgent
from llama_index.core.tools import QueryEngineTool, FunctionTool

# Tool de RAG
rag_tool = QueryEngineTool.from_defaults(
    query_engine=index.as_query_engine(),
    name="documentos_empresa",
    description="Documentos internos: contratos, políticas, relatórios financeiros"
)

# Tool de função customizada
def buscar_cotacao(moeda: str) -> str:
    """Busca cotação atual de uma moeda. Input: código da moeda (ex: USD, EUR)"""
    # chamada a API de câmbio
    return f"Cotação de {moeda}: 5.10 BRL"

cotacao_tool = FunctionTool.from_defaults(fn=buscar_cotacao)

agent = ReActAgent.from_tools(
    tools=[rag_tool, cotacao_tool],
    llm=llm,
    verbose=True,
    max_iterations=10
)

response = agent.chat(
    "Qual é o valor do contrato em dólares? O contrato está em reais. "
    "Converta para USD usando a cotação atual."
)
```

---

## Controles de segurança para Agentic RAG

Agentes autônomos precisam de guardrails — sem eles, podem executar ações não intencionais ou entrar em loop infinito.

```python
agent_executor = AgentExecutor(
    agent=agent,
    tools=tools,
    max_iterations=5,          # limite de iterações
    max_execution_time=30,     # timeout em segundos
    handle_parsing_errors=True,# não quebra com output malformado do LLM
    early_stopping_method="generate"  # força resposta ao atingir limite
)
```

**Boas práticas:**
- Sempre definir `max_iterations` (nunca deixar ilimitado)
- Usar `timeout` para proteger contra loops
- Auditar as ações do agente via callbacks (LangSmith, LlamaTrace)
- Ferramentas destrutivas (delete, write) devem ter confirmação humana (Human-in-the-Loop)
- Validar outputs do agente antes de apresentar ao usuário

---

## Quando usar Agentic RAG

| Cenário | Abordagem |
|---|---|
| Perguntas simples sobre documentos | RAG clássico — agents são overhead |
| Perguntas que precisam de múltiplas fontes | Sub-Question Engine ou Agent |
| Tarefas que combinam RAG + ação (criar ticket, enviar email) | ✅ Agent com tools |
| Análises iterativas (não sabe quantos passos vai precisar) | ✅ ReAct Agent |
| Sistemas de produção com alta confiabilidade exigida | ⚠️ Testar extensivamente |

---

## Leitura seguinte

- [01 Métricas RAGAS](../06-avaliacao/01-metricas-ragas.md)
- [07-deployment / Guia de escolha](../07-deployment/00-guia-de-escolha.md)
