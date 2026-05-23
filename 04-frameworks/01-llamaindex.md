# LlamaIndex

> Framework Python especializado em conectar dados privados a LLMs. É a referência dominante para pipelines de RAG avançado.

---

## Filosofia e arquitetura

LlamaIndex é construído em torno de uma abstração central: **Nodes** (fragmentos de texto com metadados) e **Indexes** (estruturas que indexam Nodes para diferentes tipos de recuperação).

```
Documents → Node Parser → Nodes → Index → Query Engine → Response
```

Tudo é plugável: você troca o parser de nodes, o index, o LLM, o embedding model ou o retriever sem reescrever o pipeline.

---

## Instalação

```bash
pip install llama-index                    # núcleo
pip install llama-index-llms-openai        # integração OpenAI
pip install llama-index-embeddings-openai  # embeddings OpenAI
pip install llama-index-vector-stores-qdrant  # Qdrant como vector store
```

---

## Pipeline básico — VectorStoreIndex

```python
from llama_index.core import VectorStoreIndex, SimpleDirectoryReader, Settings
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding

# Configuração global
Settings.llm = OpenAI(model="gpt-4o-mini", temperature=0)
Settings.embed_model = OpenAIEmbedding(model="text-embedding-3-small")

# 1. Carregar documentos
docs = SimpleDirectoryReader("./data").load_data()

# 2. Indexar (chunk + embed + store) — tudo em um passo
index = VectorStoreIndex.from_documents(docs)

# 3. Query
query_engine = index.as_query_engine(similarity_top_k=5)
response = query_engine.query("Qual é a política de férias?")
print(response)
print(response.source_nodes)  # chunks usados
```

---

## Node Parsers — controle sobre chunking

```python
from llama_index.core.node_parser import (
    SentenceSplitter,
    HierarchicalNodeParser,
    MarkdownNodeParser,
    SemanticSplitterNodeParser,
)

# Splitter simples por sentença/tokens
parser = SentenceSplitter(chunk_size=512, chunk_overlap=50)

# Hierárquico — pai (2048) → filho (512) → neto (128)
parser = HierarchicalNodeParser.from_defaults(chunk_sizes=[2048, 512, 128])

# Por headers Markdown
parser = MarkdownNodeParser()

# Semântico (usa embeddings)
parser = SemanticSplitterNodeParser(
    embed_model=Settings.embed_model,
    breakpoint_percentile_threshold=95
)

nodes = parser.get_nodes_from_documents(docs)
```

---

## Document Stores com banco vetorial externo

```python
from llama_index.vector_stores.qdrant import QdrantVectorStore
from qdrant_client import QdrantClient

qdrant_client = QdrantClient(url="http://localhost:6333")

vector_store = QdrantVectorStore(
    client=qdrant_client,
    collection_name="meu_rag"
)

from llama_index.core import StorageContext
storage_context = StorageContext.from_defaults(vector_store=vector_store)

index = VectorStoreIndex.from_documents(
    docs,
    storage_context=storage_context
)
```

---

## Retrievers avançados

### AutoMergingRetriever (Parent-Child)

Busca nos nodes folha (pequenos), mas retorna o node pai (maior) para o LLM:

```python
from llama_index.core.retrievers import AutoMergingRetriever
from llama_index.core import VectorStoreIndex
from llama_index.core.node_parser import HierarchicalNodeParser, get_leaf_nodes

parser = HierarchicalNodeParser.from_defaults(chunk_sizes=[2048, 512, 128])
nodes = parser.get_nodes_from_documents(docs)
leaf_nodes = get_leaf_nodes(nodes)

# Indexar apenas os nodes folha
leaf_index = VectorStoreIndex(leaf_nodes)

# Retriever que busca folhas mas retorna pais
retriever = AutoMergingRetriever(
    leaf_index.as_retriever(similarity_top_k=12),
    storage_context=storage_context,
    verbose=True
)
```

### SentenceWindowRetriever

Indexa frases individuais, mas retorna a janela de contexto ao redor de cada frase:

```python
from llama_index.core.node_parser import SentenceWindowNodeParser
from llama_index.core.postprocessor import MetadataReplacementPostProcessor

parser = SentenceWindowNodeParser.from_defaults(
    window_size=3  # 3 frases antes e depois
)
nodes = parser.get_nodes_from_documents(docs)
index = VectorStoreIndex(nodes)

query_engine = index.as_query_engine(
    node_postprocessors=[MetadataReplacementPostProcessor(target_metadata_key="window")]
)
```

---

## Sub-Question Query Engine

Decompõe perguntas complexas em sub-perguntas menores, responde cada uma e sintetiza:

```python
from llama_index.core.query_engine import SubQuestionQueryEngine
from llama_index.core.tools import QueryEngineTool

# Criar tools a partir de índices
tools = [
    QueryEngineTool.from_defaults(
        query_engine=index_rh.as_query_engine(),
        name="politicas_rh",
        description="Contém políticas de RH, férias, benefícios e condutas"
    ),
    QueryEngineTool.from_defaults(
        query_engine=index_juridico.as_query_engine(),
        name="documentos_juridicos",
        description="Contratos, termos e obrigações legais"
    )
]

engine = SubQuestionQueryEngine.from_defaults(query_engine_tools=tools, verbose=True)

# Pergunta complexa → decomposição automática
response = engine.query(
    "Compare as políticas de férias com as obrigações legais do contrato de trabalho"
)
```

---

## Postprocessors — pós-processamento dos nodes

```python
from llama_index.core.postprocessor import (
    SimilarityPostprocessor,       # filtra por score mínimo
    KeywordNodePostprocessor,      # filtra por keywords obrigatórias
    LLMRerank,                     # reranking com LLM
)
from llama_index.core.postprocessor.cohere_rerank import CohereRerank

query_engine = index.as_query_engine(
    node_postprocessors=[
        SimilarityPostprocessor(similarity_cutoff=0.7),  # descarta baixa similaridade
        CohereRerank(api_key="...", top_n=3)             # reranking com Cohere
    ]
)
```

---

## Pontos fortes do LlamaIndex

- **RAG-first:** abstrações pensadas especificamente para ingestão e retrieval de dados
- **Hierarquia de nodes:** Parent-Child, Sentence Window, HierarchicalNodeParser são nativos
- **Sub-Question Engine:** decomposição de queries complexas sem código extra
- **Flexibilidade de index:** Vector, Summary, Knowledge Graph, Document Summary
- **Observabilidade:** integração com LlamaTrace, Arize, Langfuse

---

## Pontos fracos do LlamaIndex

- API muda frequentemente entre versões (v0.8 → v0.10 foi breaking change)
- Menos integrações com ferramentas externas (agentes, APIs, tools) que LangChain
- Curva de aprendizado maior para quem não conhece as abstrações

---

## Leitura seguinte

- [02 LangChain](./02-langchain.md)
- [03 Comparativo de frameworks](./03-comparativo.md)
- [05 Sub-Question Engine](../05-tecnicas-avancadas/05-sub-question-engine.md)
