# Caso de Uso: Agente RAG

> RAG combinado com ferramentas externas — o agente decide quando buscar documentos, quando chamar APIs e quando calcular.

---

## Por que um agente em vez de RAG simples

Um pipeline RAG tradicional sempre busca documentos. Um agente RAG **decide** o que fazer:

- Se a pergunta está na base de documentos → busca e responde
- Se precisa de dados em tempo real → chama uma API externa
- Se precisa de cálculo → usa uma calculadora
- Se a resposta precisa de múltiplas etapas → encadeia ações

---

## Arquitetura do agente

```
Usuário: "Qual o prazo do contrato XYZ e quanto faltam até o vencimento?"
                │
                ▼
         ┌─────────────┐
         │  LLM Agente │ ← pensa: preciso do prazo (documentos) e da data de hoje (tool)
         └─────────────┘
          │           │
          ▼           ▼
    [rag_search]  [data_atual]
    "contrato XYZ   "2025-07-15"
     vence 2026-01-01"
          │           │
          └─────┬─────┘
                ▼
         ┌─────────────┐
         │  LLM Agente │ ← sintetiza: "Faltam 170 dias para o vencimento"
         └─────────────┘
```

---

## Ferramentas do agente

```python
# tools.py
from langchain_core.tools import tool
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from datetime import date

embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
vectorstore = Chroma(persist_directory="storage/chroma", embedding_function=embeddings)

@tool
def rag_search(query: str) -> str:
    """Busca informações nos documentos internos da empresa. Use para perguntas sobre
    contratos, políticas internas, manuais técnicos e base de conhecimento."""
    docs = vectorstore.similarity_search(query, k=4)
    if not docs:
        return "Nenhuma informação encontrada nos documentos internos."
    return "\n\n---\n\n".join(
        f"[Fonte: {d.metadata.get('source', 'desconhecida')}]\n{d.page_content}"
        for d in docs
    )

@tool
def get_current_date() -> str:
    """Retorna a data atual. Use quando precisar calcular prazos ou datas relativas."""
    return date.today().isoformat()

@tool
def calculate(expression: str) -> str:
    """Calcula expressões matemáticas simples. Use para cálculos numéricos.
    Exemplo: '365 - 170' ou '1500 * 0.15'"""
    try:
        # Permitir apenas operações matemáticas seguras
        allowed = set("0123456789+-*/()., ")
        if any(c not in allowed for c in expression):
            return "Expressão inválida — apenas operações matemáticas básicas"
        result = eval(expression, {"__builtins__": {}}, {})  # noqa: S307
        return str(result)
    except Exception as e:
        return f"Erro no cálculo: {e}"
```

---

## Agente com LangChain

```python
# agent.py
from langchain_openai import ChatOpenAI
from langchain.agents import create_react_agent, AgentExecutor
from langchain import hub
from tools import rag_search, get_current_date, calculate
import os

tools = [rag_search, get_current_date, calculate]

llm = ChatOpenAI(model="gpt-4o", temperature=0)    # gpt-4o é mais confiável para agentes

# Prompt ReAct pré-pronto do LangChain Hub
prompt = hub.pull("hwchase17/react")

agent = create_react_agent(llm=llm, tools=tools, prompt=prompt)

executor = AgentExecutor(
    agent=agent,
    tools=tools,
    verbose=True,           # mostrar raciocínio
    max_iterations=10,      # evitar loops infinitos
    handle_parsing_errors=True,
    return_intermediate_steps=True
)
```

---

## API do agente

```python
# main.py
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, field_validator
from typing import List
from langchain_core.messages import HumanMessage, AIMessage
import json
from agent import executor

app = FastAPI()

class Message(BaseModel):
    role: str
    content: str

class AgentRequest(BaseModel):
    question: str
    history: List[Message] = []

    @field_validator("question")
    @classmethod
    def validate_question(cls, v):
        v = v.strip()
        if not v or len(v) > 2000:
            raise ValueError("Pergunta inválida")
        return v

@app.post("/agent")
async def run_agent(request: AgentRequest):
    chat_history = [
        HumanMessage(content=m.content) if m.role == "user"
        else AIMessage(content=m.content)
        for m in request.history
    ]

    result = executor.invoke({
        "input": request.question,
        "chat_history": chat_history
    })

    # Extrair passos intermediários para transparência
    steps = [
        {
            "thought": str(step[0].log),
            "tool": step[0].tool,
            "output": str(step[1])
        }
        for step in result.get("intermediate_steps", [])
    ]

    return {
        "answer": result["output"],
        "steps": steps
    }
```

---

## Exemplo de execução

**Pergunta:** "Qual o salário base descrito no contrato do funcionário João Silva e quanto é a contribuição previdenciária de 11%?"

**Trace do agente:**

```
Thought: Preciso encontrar o salário do João Silva nos documentos.
Action: rag_search
Action Input: "contrato João Silva salário base"
Observation: [Fonte: contratos/joao-silva.pdf] ... salário base de R$ 5.800,00 ...

Thought: Agora preciso calcular 11% de R$ 5.800,00.
Action: calculate
Action Input: 5800 * 0.11
Observation: 638.0

Thought: Tenho todas as informações necessárias.
Final Answer: O salário base do João Silva é R$ 5.800,00 e a contribuição
previdenciária de 11% corresponde a R$ 638,00.
```

---

## Agente com LlamaIndex

```python
from llama_index.core.agent import ReActAgent
from llama_index.core.tools import FunctionTool, QueryEngineTool
from llama_index.llms.openai import OpenAI
from llama_index.core import VectorStoreIndex, SimpleDirectoryReader

# Construir índice
documents = SimpleDirectoryReader("docs/").load_data()
index = VectorStoreIndex.from_documents(documents)
query_engine = index.as_query_engine()

# Ferramenta RAG
rag_tool = QueryEngineTool.from_defaults(
    query_engine=query_engine,
    name="busca_documentos",
    description="Busca informações nos documentos internos. Use para contratos, políticas e manuais."
)

# Ferramenta personalizada
def get_date() -> str:
    """Retorna a data atual."""
    return date.today().isoformat()

date_tool = FunctionTool.from_defaults(fn=get_date)

agent = ReActAgent.from_tools(
    tools=[rag_tool, date_tool],
    llm=OpenAI(model="gpt-4o"),
    verbose=True,
    max_iterations=10
)

response = agent.chat("Qual o prazo do contrato ABC e quantos dias faltam?")
```

---

## Guardrails importantes

```python
# Limitar complexidade e custo
executor = AgentExecutor(
    agent=agent,
    tools=tools,
    max_iterations=8,          # no máximo 8 ciclos Thought/Action
    max_execution_time=30.0,   # timeout em segundos
    handle_parsing_errors=True # não quebrar em erros de parsing do LLM
)
```

---

## Leitura seguinte

- [Técnicas avançadas de RAG](../05-tecnicas-avancadas/07-agentic-rag.md)
- [Referências e links](../10-referencias/01-links.md)
