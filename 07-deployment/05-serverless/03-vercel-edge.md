# RAG com Vercel

> Vercel como plataforma para o frontend e API Routes de RAG — entendendo as limitações e o padrão correto de arquitetura.

---

## O que o Vercel suporta (e o que não suporta)

| Recurso | Suporte | Observação |
|---|---|---|
| **API Routes (Node.js)** | ✅ | Até 4.5MB de bundle, 10s de timeout (Hobby) / 300s (Pro) |
| **Python Serverless** | ✅ | Runtime Python via `api/` folder |
| **Edge Functions** | ✅ | Runtime reduzido, sem Node.js built-ins |
| **Qdrant / Chroma locais** | ❌ | Sem sistema de arquivos persistente |
| **Modelos locais (Ollama)** | ❌ | Sem GPU, sem memória suficiente |
| **LLMs via API (OpenAI)** | ✅ | Funciona perfeitamente |
| **Vector stores externos** | ✅ | Pinecone, Qdrant Cloud, Supabase |
| **Streaming** | ✅ | Via Vercel AI SDK |

**Conclusão:** Vercel é excelente como **frontend + API de orquestração**, mas o vector store e o LLM devem ser externos.

---

## Arquitetura recomendada com Vercel

```
Browser / App
    │
    ▼
Vercel (Next.js)
  ├── /api/query — API Route (Node.js)
  │       │
  │       ├── OpenAI API (embeddings + LLM)
  │       └── Qdrant Cloud / Pinecone (vector store externo)
  │
  └── Frontend (React/Next.js) — interface do chat
```

---

## API Route em Python (Vercel Serverless)

```python
# api/query.py
from http.server import BaseHTTPRequestHandler
import json
import os
from openai import OpenAI
from qdrant_client import QdrantClient

# Inicialização reutilizada entre invocações warm
openai_client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
qdrant_client = QdrantClient(
    url=os.environ["QDRANT_URL"],
    api_key=os.environ["QDRANT_API_KEY"]
)

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(content_length))
        question = body.get("question", "").strip()

        if not question:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Pergunta vazia"}).encode())
            return

        # Embed a query
        emb_response = openai_client.embeddings.create(
            input=question,
            model="text-embedding-3-small"
        )
        query_vector = emb_response.data[0].embedding

        # Buscar no Qdrant Cloud
        results = qdrant_client.query_points(
            collection_name="base_conhecimento",
            query=query_vector,
            limit=5
        )
        context = "\n\n".join(r.payload.get("text", "") for r in results.points)

        # Gerar resposta
        completion = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Responda usando apenas o contexto fornecido."},
                {"role": "user", "content": f"Contexto:\n{context}\n\nPergunta: {question}"}
            ],
            temperature=0
        )
        answer = completion.choices[0].message.content

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"answer": answer}).encode())
```

---

## Vercel AI SDK — streaming com Next.js (TypeScript)

O Vercel AI SDK é a forma mais integrada de fazer RAG com streaming no Vercel:

```typescript
// app/api/chat/route.ts  (Next.js App Router)
import { streamText } from "ai";
import { openai } from "@ai-sdk/openai";
import { QdrantClient } from "@qdrant/js-client-rest";

const qdrant = new QdrantClient({
  url: process.env.QDRANT_URL!,
  apiKey: process.env.QDRANT_API_KEY,
});

export async function POST(req: Request) {
  const { messages } = await req.json();
  const lastMessage = messages[messages.length - 1].content as string;

  // Embed e buscar contexto
  const embeddingResponse = await fetch("https://api.openai.com/v1/embeddings", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${process.env.OPENAI_API_KEY}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ input: lastMessage, model: "text-embedding-3-small" }),
  });
  const { data } = await embeddingResponse.json();
  const queryVector = data[0].embedding;

  const results = await qdrant.query("base_conhecimento", {
    query: queryVector,
    limit: 5,
    with_payload: true,
  });
  const context = results.points
    .map((p) => p.payload?.text as string)
    .join("\n\n");

  // Streaming com Vercel AI SDK
  const result = streamText({
    model: openai("gpt-4o-mini"),
    system: "Responda usando apenas o contexto fornecido. Se não souber, diga que não encontrou.",
    messages: [
      {
        role: "user",
        content: `Contexto:\n${context}\n\nPergunta: ${lastMessage}`,
      },
    ],
  });

  return result.toDataStreamResponse();
}
```

```typescript
// app/page.tsx — frontend com streaming automático
"use client";
import { useChat } from "ai/react";

export default function ChatPage() {
  const { messages, input, handleInputChange, handleSubmit, isLoading } =
    useChat({ api: "/api/chat" });

  return (
    <div>
      {messages.map((m) => (
        <div key={m.id}>
          <strong>{m.role}:</strong> {m.content}
        </div>
      ))}
      <form onSubmit={handleSubmit}>
        <input value={input} onChange={handleInputChange} disabled={isLoading} />
        <button type="submit" disabled={isLoading}>Enviar</button>
      </form>
    </div>
  );
}
```

---

## vercel.json — configurações

```json
{
  "functions": {
    "api/query.py": {
      "runtime": "python3.11",
      "maxDuration": 60
    },
    "app/api/chat/route.ts": {
      "maxDuration": 60
    }
  },
  "env": {
    "OPENAI_API_KEY": "@openai-api-key",
    "QDRANT_URL": "@qdrant-url",
    "QDRANT_API_KEY": "@qdrant-api-key"
  }
}
```

---

## Limitações e mitigações

| Limitação | Mitigação |
|---|---|
| Timeout 10s (Hobby) / 300s (Pro) | Plano Pro para RAG com LLMs lentos |
| Sem sistema de arquivos persistente | Vector store externo (Qdrant Cloud, Pinecone) |
| Bundle máximo 4.5MB (Edge) / 250MB (Serverless) | Usar fetch HTTP direto em vez de SDKs pesados em Edge |
| Sem GPU | LLMs via API apenas |
| Cold start em Edge | Aceitável (< 200ms) |

---

## Leitura seguinte

- [Kubernetes — arquitetura](../06-kubernetes/01-arquitetura.md)
- [Chatbot de documentos (caso de uso)](../../09-casos-de-uso/01-chatbot-documentos.md)
