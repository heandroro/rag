# Como Avaliar na Prática

> Processo para construir um conjunto de avaliação, executar métricas e iterar até atingir qualidade de produção.

---

## Ciclo de melhoria

```
1. Construir eval set (perguntas + respostas de referência)
        ↓
2. Rodar pipeline RAG em todo o eval set
        ↓
3. Calcular métricas RAGAS
        ↓
4. Identificar qual etapa está falhando (retrieval ou generation)
        ↓
5. Aplicar melhoria específica (chunking, hybrid search, reranking, prompt)
        ↓
6. Rodar métricas novamente — comparar com baseline
        ↓
7. Repetir até atingir thresholds mínimos para produção
```

---

## Etapa 1 — Construir o eval set

Um bom eval set tem 50–200 pares pergunta/resposta cobrindo os casos de uso reais.

**Como construir:**

### Opção A: Geração automática com LLM (Testset Generator)

```python
from ragas.testset import TestsetGenerator
from ragas.testset.evolutions import simple, reasoning, multi_context
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

generator_llm = ChatOpenAI(model="gpt-4o")
critic_llm = ChatOpenAI(model="gpt-4o")
embeddings = OpenAIEmbeddings()

generator = TestsetGenerator.from_langchain(
    generator_llm=generator_llm,
    critic_llm=critic_llm,
    embeddings=embeddings
)

testset = generator.generate_with_langchain_docs(
    documents=docs,
    test_size=50,
    distributions={
        simple: 0.5,          # perguntas simples e diretas
        reasoning: 0.25,      # perguntas que requerem raciocínio
        multi_context: 0.25   # perguntas que requerem múltiplos chunks
    }
)

testset.to_pandas().to_csv("eval_set.csv", index=False)
```

### Opção B: Curadoria manual

Curadoria manual é mais trabalhosa mas produz eval sets mais alinhados ao uso real:

```python
eval_data = [
    {
        "question": "Qual é o prazo para cancelar sem multa?",
        "ground_truth": "O prazo para cancelamento sem multa é de 7 dias corridos após a contratação, conforme o Código de Defesa do Consumidor.",
        "source_doc": "contrato-servico-v2.pdf",
        "category": "cancelamento"
    },
    {
        "question": "Quem autoriza férias coletivas?",
        "ground_truth": "Férias coletivas são autorizadas pelo empregador e precisam de comunicação ao sindicato e ao MTE com antecedência mínima de 15 dias.",
        "source_doc": "politica-rh-2024.pdf",
        "category": "ferias"
    }
    # ... 48 casos mais
]
```

---

## Etapa 2 — Rodar o pipeline no eval set

```python
from langchain_openai import ChatOpenAI
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
import pandas as pd

# Pipeline RAG
llm = ChatOpenAI(model="gpt-4o-mini")
vectorstore = Chroma(collection_name="base", embedding_function=OpenAIEmbeddings())
retriever = vectorstore.as_retriever(search_kwargs={"k": 5})

prompt = ChatPromptTemplate.from_template("""
Responda à pergunta usando apenas as informações do contexto abaixo.
Se a informação não estiver no contexto, diga que não encontrou.

Contexto: {context}
Pergunta: {question}
Resposta:""")

chain = (
    {"context": retriever | (lambda docs: "\n\n".join(d.page_content for d in docs)),
     "question": lambda x: x}
    | prompt
    | llm
    | StrOutputParser()
)

# Rodar para todo o eval set
eval_df = pd.read_csv("eval_set.csv")
results = []

for _, row in eval_df.iterrows():
    question = row["question"]
    docs = retriever.invoke(question)
    answer = chain.invoke(question)
    
    results.append({
        "question": question,
        "answer": answer,
        "contexts": [d.page_content for d in docs],
        "ground_truth": row["ground_truth"]
    })

from datasets import Dataset
eval_dataset = Dataset.from_list(results)
```

---

## Etapa 3 — Calcular métricas

```python
from ragas import evaluate
from ragas.metrics import faithfulness, answer_relevancy, context_recall, context_precision

result = evaluate(
    dataset=eval_dataset,
    metrics=[faithfulness, answer_relevancy, context_recall, context_precision]
)

print(result)

# Salvar baseline para comparação
result.to_pandas().to_csv("metrics_baseline.csv", index=False)
```

---

## Etapa 4 — Diagnosticar e iterar

### Fluxo de diagnóstico

```
Scores baixos?
    │
    ├── Context Recall < 0.8
    │   ├── Chunking muito pequeno → aumentar chunk_size
    │   ├── k muito baixo → aumentar similarity_top_k
    │   ├── Embedding fraco → trocar modelo de embedding
    │   └── Vocabulário mismatch → hybrid search, HyDE, multi-query
    │
    ├── Context Precision < 0.8
    │   ├── k muito alto → reduzir, adicionar reranking
    │   └── Base sem separação por domínio → namespaces, filtros
    │
    ├── Faithfulness < 0.8
    │   ├── Prompt não enfatiza "use apenas o contexto"
    │   └── Contexto muito longo → LLM ignora partes (lost in the middle)
    │
    └── Answer Relevancy < 0.8
        ├── Prompt muito genérico
        ├── LLM respondendo de forma evasiva
        └── Sistema prompt precisa de exemplos (few-shot)
```

---

## Comparando versões do pipeline

```python
# Depois de fazer melhorias, comparar com baseline
import pandas as pd

baseline = pd.read_csv("metrics_baseline.csv")
new_version = result.to_pandas()

comparison = pd.DataFrame({
    "Métrica": baseline.columns,
    "Baseline": baseline.values[0],
    "Nova versão": new_version.values[0],
    "Delta": new_version.values[0] - baseline.values[0]
})

print(comparison.to_string(index=False))
```

---

## Thresholds sugeridos para produção

| Métrica | Mínimo para MVP | Alvo de produção |
|---|---|---|
| Faithfulness | 0.75 | > 0.85 |
| Answer Relevancy | 0.75 | > 0.85 |
| Context Recall | 0.70 | > 0.80 |
| Context Precision | 0.65 | > 0.75 |

---

## Avaliação contínua em produção

Após o deploy, monitore a qualidade em produção:

- **Log todas as queries e respostas** com metadados (latência, tokens usados, retriever scores)
- **Amostras periódicas:** humanos avaliam 5% das interações por semana
- **Thumbs up/down:** feedback simples dos usuários já é sinal valioso
- **Re-evaluate após cada atualização da base** — novos documentos podem degradar métricas

---

## Leitura seguinte

- [07-deployment / Guia de escolha](../07-deployment/00-guia-de-escolha.md)
- [08-segurança / Boas práticas](../08-seguranca/02-boas-praticas.md)
