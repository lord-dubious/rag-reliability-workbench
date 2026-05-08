# Architecture

RAG Reliability Workbench keeps the entire RAG evaluation loop local and deterministic: source documents, chunks, questions, retrieval results, answer checks, and dashboard metrics are all stored in SQLite.

```mermaid
flowchart TB
    subgraph Ingestion[Corpus and benchmark fixtures]
        Docs[Documents]
        Chunks[Chunks]
        Questions[Questions with expected citations]
    end
    subgraph Runs[Retrieval run comparison]
        Baseline[Keyword baseline]
        Hybrid[Hybrid candidate]
        Regression[Chunking regression]
    end
    subgraph Evidence[Evidence and answer support]
        Retrieved[RetrievedChunk rows]
        Checks[AnswerCheck rows]
        Summary[DashboardSummary]
    end
    subgraph Delivery[Local app]
        Repo[SQLite repository]
        API[FastAPI API]
        UI[Static dashboard]
    end
    Docs --> Chunks --> Questions
    Questions --> Baseline
    Questions --> Hybrid
    Questions --> Regression
    Baseline --> Retrieved
    Hybrid --> Retrieved
    Regression --> Retrieved
    Retrieved --> Checks --> Summary --> Repo --> API --> UI
```

## Boundaries

- No remote embeddings or LLM APIs are called.
- Regression examples are deterministic and intentionally reviewable.
- Metrics are explainable enough for code review rather than benchmark marketing.
