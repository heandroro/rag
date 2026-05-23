# Estratégias de Chunking

> As 5 principais estratégias de chunking, quando usar cada uma e seus trade-offs.

---

## 1. Fixed-Size Chunking (Tamanho Fixo)

**Como funciona:** divide o texto em blocos de `N` tokens ou caracteres, independentemente do conteúdo. É a estratégia mais simples e mais usada.

```python
# LangChain — RecursiveCharacterTextSplitter no modo fixo
from langchain.text_splitter import CharacterTextSplitter

splitter = CharacterTextSplitter(
    chunk_size=512,      # tokens ou chars dependendo da implementação
    chunk_overlap=50,
    separator="\n\n"     # quebra preferencial
)

chunks = splitter.split_text(documento)
```

**Vantagens:**
- Simples de implementar e entender
- Tamanho previsível — facilita dimensionamento do índice
- Funciona bem para textos homogêneos (artigos, emails, posts)

**Desvantagens:**
- Pode cortar no meio de uma frase ou parágrafo
- Ignora a estrutura semântica do documento

**Quando usar:** ponto de partida para qualquer projeto. Use esta estratégia primeiro e só troque se os resultados forem insatisfatórios.

---

## 2. Recursive Character Text Splitting

**Como funciona:** tenta dividir usando uma lista de separadores em ordem de preferência. Se o texto ainda for grande demais após dividir pelo primeiro separador, tenta o próximo.

Ordem padrão: `["\n\n", "\n", ". ", " ", ""]`

Isso tenta preservar: parágrafos → linhas → frases → palavras → caracteres.

```python
# LangChain — RecursiveCharacterTextSplitter
from langchain.text_splitter import RecursiveCharacterTextSplitter

splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=100,
    separators=["\n\n", "\n", ". ", " ", ""]
)

chunks = splitter.split_text(documento)
```

**Vantagens:**
- Respeita estrutura natural do texto (parágrafos, frases)
- Produz chunks mais coerentes que fixed-size puro
- Flexível via configuração de separadores

**Desvantagens:**
- Chunks podem variar de tamanho significativamente
- Ainda ignora semântica — divide pelo formato, não pelo conteúdo

**Quando usar:** padrão LangChain, boa escolha para texto geral. Melhor que fixed-size puro para a maioria dos casos.

---

## 3. Document Structure-Based Chunking (Por Estrutura do Documento)

**Como funciona:** usa a estrutura nativa do documento (cabeçalhos, seções, tags HTML, capítulos) como fronteiras de chunk.

### Markdown
```python
# LangChain — MarkdownHeaderTextSplitter
from langchain.text_splitter import MarkdownHeaderTextSplitter

headers_to_split_on = [
    ("#", "Header 1"),
    ("##", "Header 2"),
    ("###", "Header 3"),
]

splitter = MarkdownHeaderTextSplitter(headers_to_split_on=headers_to_split_on)
chunks = splitter.split_text(markdown_text)

# Resultado: cada chunk carrega metadados dos headers pai
# {"content": "...", "metadata": {"Header 1": "Políticas de RH", "Header 2": "Férias"}}
```

### HTML
```python
from langchain.text_splitter import HTMLHeaderTextSplitter

headers_to_split_on = [("h1", "h1"), ("h2", "h2"), ("h3", "h3")]
splitter = HTMLHeaderTextSplitter(headers_to_split_on=headers_to_split_on)
chunks = splitter.split_text(html_content)
```

### PDF com estrutura
```python
# unstructured — detecta automaticamente títulos, parágrafos, tabelas
from unstructured.partition.pdf import partition_pdf

elements = partition_pdf("documento.pdf", strategy="hi_res")
# elements: lista de Title, NarrativeText, Table, etc.
```

**Vantagens:**
- Chunks carregam metadados estruturais (seção, capítulo) úteis para filtros
- Respeita a lógica do autor do documento
- Excelente para wikis, documentação técnica, manuais bem estruturados

**Desvantagens:**
- Seções podem ser muito longas ou muito curtas
- Requer pré-processamento por tipo de arquivo

**Quando usar:** documentos bem estruturados (wikis, Confluence, documentação técnica, manuais com índice).

---

## 4. Semantic Chunking (Chunking Semântico)

**Como funciona:** identifica onde o texto muda de tema usando embeddings. Divide nos pontos de maior "distância semântica" entre frases consecutivas.

Algoritmo:
1. Divide o texto em frases individuais
2. Agrupa cada frase com suas vizinhas em janelas
3. Gera embedding para cada janela
4. Calcula a distância semântica entre janelas consecutivas
5. Identifica picos de distância (mudanças de tema)
6. Usa esses picos como fronteiras de chunk

```python
# LangChain — SemanticChunker
from langchain_experimental.text_splitter import SemanticChunker
from langchain_openai.embeddings import OpenAIEmbeddings

splitter = SemanticChunker(
    OpenAIEmbeddings(),
    breakpoint_threshold_type="percentile",  # ou "standard_deviation", "interquartile"
    breakpoint_threshold_amount=95           # percentil de corte
)

chunks = splitter.split_text(documento)
```

**Vantagens:**
- Chunks são semanticamente coerentes (falam sobre o mesmo tema)
- Não corta no meio de um argumento ou ideia
- Produz os embeddings mais "limpos" para retrieval

**Desvantagens:**
- Mais lento (precisa gerar embeddings de todas as frases durante o chunking)
- Custo adicional de embedding na ingestão
- Tamanho dos chunks é imprevisível

**Quando usar:** documentos densos onde a mudança de tema é frequente e os chunks precisam ser semanticamente coesos (papers acadêmicos, relatórios analíticos, transcrições longas).

---

## 5. Contextual Chunking (LLM-Assisted)

**Como funciona:** usa um LLM para gerar uma descrição contextual de cada chunk com base no documento completo. Essa descrição é concatenada ao chunk antes de gerar o embedding — enriquecendo o vetor com contexto do documento pai.

Técnica introduzida pela Anthropic como "Contextual Retrieval" (2024).

```python
# Pseudocódigo conceitual
PROMPT_CONTEXTUALIZACAO = """
Documento completo:
<document>
{documento_completo}
</document>

Chunk a contextualizar:
<chunk>
{chunk}
</chunk>

Gere uma breve descrição de 1-2 frases situando este chunk dentro do documento,
sem repetir o conteúdo do chunk. Seja conciso e específico.
"""

for chunk in chunks:
    contexto = llm.complete(PROMPT_CONTEXTUALIZACAO.format(
        documento_completo=doc,  # cacheado no prompt para eficiência
        chunk=chunk
    ))
    chunk_enriquecido = f"{contexto}\n\n{chunk}"
    vetor = embed(chunk_enriquecido)
    store.upsert(vetor, metadata={"text": chunk, "context": contexto})
```

**Vantagens:**
- Chunks sem contexto suficiente (ex.: "O prazo é de 15 dias") ganham contexto ("No contexto das políticas de recurso do manual de RH, o prazo é de 15 dias")
- Melhora significativamente retrieval em documentos com referências cruzadas
- Reduz drasticamente resultados irrelevantes

**Desvantagens:**
- Custo: 1 chamada de LLM por chunk na ingestão
- Lentidão na ingestão
- Usar caching de prompt (Anthropic prompt caching) para reduzir custo quando o documento é repetido

**Quando usar:** quando a precisão é crítica e o custo de ingestão é aceitável. Ideal para bases de conhecimento com documentos longos onde trechos isolados perdem significado.

---

## Estratégias complementares

### Chunk Expansion (Expansão em recuperação)

Não é uma estratégia de chunking em si, mas um pós-processamento no retrieval: quando um chunk é recuperado, busca também os chunks vizinhos para fornecer mais contexto ao LLM.

```python
# Ao recuperar chunk_42, buscar também chunk_41 e chunk_43
def retrieve_with_expansion(query, store, window=1):
    top_chunks = store.similarity_search(query, top_k=5)
    expanded = []
    for chunk in top_chunks:
        idx = chunk.metadata["chunk_index"]
        neighbors = store.get_by_index_range(idx - window, idx + window)
        expanded.extend(neighbors)
    return deduplicate(expanded)
```

### Parent-Child Chunking (LlamaIndex)

Indexa chunks pequenos (para retrieval preciso) mas retorna o chunk pai maior (para contexto rico ao LLM).

```python
# LlamaIndex — HierarchicalNodeParser
from llama_index.core.node_parser import HierarchicalNodeParser, get_leaf_nodes

parser = HierarchicalNodeParser.from_defaults(
    chunk_sizes=[2048, 512, 128]  # pai → filho → neto
)
nodes = parser.get_nodes_from_documents(docs)
leaf_nodes = get_leaf_nodes(nodes)  # apenas os mais pequenos para indexar

# Retrieval: busca em leaf_nodes, retorna o parent para o LLM
```

---

## Leitura seguinte

- [03 Guia de escolha de chunking](./03-guia-de-escolha.md)
