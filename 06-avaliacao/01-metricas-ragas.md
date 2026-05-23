# Métricas de Avaliação com RAGAS

> Framework para medir objetivamente a qualidade de um pipeline RAG — sem depender de avaliação manual.

---

## Por que avaliar RAG é difícil

Em RAG há duas etapas independentes que podem falhar:
1. **Retrieval:** os chunks certos foram recuperados?
2. **Generation:** a resposta gerada é fiel aos chunks e relevante à query?

Avaliar apenas a resposta final não é suficiente — você precisa saber *onde* o pipeline está falhando.

---

## As 4 métricas centrais do RAGAS

### 1. Faithfulness (Fidelidade)

**"A resposta gerada está factualmente alinhada com os chunks recuperados?"**

- Mede se o LLM inventou informações ou usou apenas o que estava no contexto
- Score 0–1. Score baixo = LLM alucinando sobre o contexto

```
Contexto: "O prazo é de 30 dias úteis"
Resposta gerada: "O prazo é de 30 dias corridos"
→ Faithfulness: baixo — "úteis" vs "corridos"
```

### 2. Answer Relevancy (Relevância da Resposta)

**"A resposta gerada realmente responde à pergunta feita?"**

- O LLM pode ser fiel ao contexto mas responder outra coisa
- Score 0–1. Score baixo = resposta evasiva ou fora do assunto

```
Query: "Qual é o prazo para recurso?"
Resposta: "O sistema aceita recursos. Para mais informações, consulte o setor jurídico."
→ Answer Relevancy: baixo — não respondeu a pergunta diretamente
```

### 3. Context Recall (Recall do Contexto)

**"Os chunks recuperados cobrem a resposta esperada (ground truth)?"**

- Requer um conjunto de referência (ground truth answers)
- Score 0–1. Score baixo = retriever perdendo informações relevantes

### 4. Context Precision (Precisão do Contexto)

**"Quanto do contexto recuperado é realmente relevante para a query?"**

- Mede o ruído nos chunks — chunks irrelevantes aumentam custo e degradam a resposta
- Score 0–1. Score baixo = retriever trazendo muita coisa desnecessária

---

## Instalação e uso básico

```python
pip install ragas langchain-openai
```

```python
from ragas import evaluate
from ragas.metrics import (
    faithfulness,
    answer_relevancy,
    context_recall,
    context_precision
)
from datasets import Dataset

# Dataset de avaliação
eval_data = {
    "question": [
        "Qual é o prazo para recurso administrativo?",
        "Quem pode solicitar férias coletivas?"
    ],
    "answer": [
        "O prazo para recurso é de 30 dias úteis.",
        "O empregador pode conceder férias coletivas mediante negociação."
    ],
    "contexts": [
        ["...prazo de 30 dias úteis contados da notificação..."],
        ["...férias coletivas podem ser concedidas pelo empregador..."]
    ],
    "ground_truth": [
        "O prazo é 30 dias úteis.",
        "Férias coletivas são concedidas pelo empregador."
    ]
}

dataset = Dataset.from_dict(eval_data)

result = evaluate(
    dataset=dataset,
    metrics=[faithfulness, answer_relevancy, context_recall, context_precision]
)

print(result)
# {'faithfulness': 0.95, 'answer_relevancy': 0.88, 'context_recall': 0.92, ...}
```

---

## Avaliação sem ground truth (LLM-as-judge)

Para `context_recall` é necessário ground truth. Para `faithfulness` e `answer_relevancy`, o RAGAS usa o próprio LLM como juiz — sem necessidade de respostas de referência:

```python
from ragas.metrics import faithfulness, answer_relevancy
# Só essas duas rodam sem ground_truth

result = evaluate(
    dataset=dataset_sem_ground_truth,
    metrics=[faithfulness, answer_relevancy]
)
```

---

## Interpretando os scores

| Métrica | < 0.7 | 0.7–0.85 | > 0.85 |
|---|---|---|---|
| **Faithfulness** | LLM alucinando muito | Aceitável em dev | Produção |
| **Answer Relevancy** | Respostas fora do assunto | Revisar prompts | Bom |
| **Context Recall** | Retriever perdendo info | Ajustar k ou chunking | Bom |
| **Context Precision** | Muitos chunks irrelevantes | Ajustar k ou reranking | Bom |

---

## Problemas comuns e o que ajustar

| Sintoma | Causa provável | Remédio |
|---|---|---|
| Faithfulness < 0.7 | LLM ignora o contexto | Ajustar o prompt — enfatizar "responda apenas baseado no contexto" |
| Answer Relevancy < 0.7 | Prompt vago, contexto irrelevante | Melhorar chunking, hybrid search |
| Context Recall < 0.7 | Retriever perdendo chunks relevantes | Aumentar k, usar hybrid search, HyDE |
| Context Precision < 0.7 | Retriever trazendo lixo | Reranking, filtros de metadados, namespace separation |

---

## Leitura seguinte

- [02 Como avaliar na prática](./02-como-avaliar.md)
- [05 Técnicas avançadas para melhorar recall](../05-tecnicas-avancadas/04-multi-query.md)
