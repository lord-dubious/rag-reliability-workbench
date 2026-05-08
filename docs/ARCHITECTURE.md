# Architecture

RAG Reliability Workbench keeps the RAG evaluation loop local and deterministic: source documents, chunks, questions, computed retrieval results, answer checks, and dashboard metrics are all stored in SQLite.

```mermaid
flowchart TB
    subgraph Ingestion[Corpus and benchmark fixtures]
        Docs[Documents]
        Chunks[Chunks]
        Questions[Questions with expected citations]
    end
    subgraph Runtime[Live local evaluation]
        Request[POST /api/runs/evaluate]
        Ranker[Keyword-overlap ranker]
        TopK[Top-K evidence selection]
        Checks[Answer support and citation scoring]
    end
    subgraph Seeded[Seeded comparison runs]
        Baseline[Keyword baseline]
        Hybrid[Hybrid candidate]
        Regression[Chunking regression]
    end
    subgraph Delivery[Local app]
        Repo[SQLite repository]
        API[FastAPI API]
        UI[Static dashboard]
    end
    Docs --> Chunks --> Questions
    Questions --> Request --> Ranker --> TopK --> Checks
    Questions --> Baseline
    Questions --> Hybrid
    Questions --> Regression
    Baseline --> Repo
    Hybrid --> Repo
    Regression --> Repo
    Checks --> Repo --> API --> UI
    UI -. run local evaluation .-> Request
```

## Local Evaluation Boundary

`POST /api/runs/evaluate` accepts a run label, optional run id, retriever name, and `top_k`. The repository ranks the local chunks against every seeded question, stores `RetrievedChunk` and `AnswerCheck` rows, and returns a full `RunDetail`.

The scorer is deliberately simple and reviewable:

- Tokenize the question, tags, chunk heading, and chunk text.
- Rank chunks by keyword overlap.
- Score answer support from citation recall and precision.
- Mark the run as regressed when the top-ranked evidence misses the expected citation.

## Boundaries

- No remote embeddings or LLM APIs are called.
- Regression examples and live evaluations are deterministic and intentionally reviewable.
- Metrics are explainable enough for code review rather than benchmark marketing.
- This is not a production vector store or benchmark suite; it is a local RAG reliability workbench.
