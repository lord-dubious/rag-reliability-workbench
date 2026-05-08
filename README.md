# RAG Reliability Workbench

Local-first dashboard for measuring RAG retrieval quality, citation coverage, answer support, and regression risk against deterministic portfolio documents. It now includes a live local retriever path so the dashboard can create reviewable reliability runs instead of only displaying seeded fixtures.

![RAG Reliability Workbench dashboard](docs/assets/dashboard.png)

## Architecture

```mermaid
flowchart TB
    subgraph Corpus[Local corpus]
        Docs[Portfolio documents]
        Chunks[Deterministic chunks]
        Questions[Reliability questions]
    end
    subgraph Runtime[Live local evaluation]
        Evaluate[POST /api/runs/evaluate]
        Ranker[Keyword overlap retriever]
        Evidence[Top-K RetrievedChunk rows]
        Checks[AnswerCheck scoring]
    end
    subgraph App[FastAPI workbench]
        API[/api summary, corpus, runs/]
        UI[Browser dashboard]
        DB[(SQLite)]
    end
    Docs --> Chunks --> Questions
    Questions --> Evaluate --> Ranker --> Evidence --> Checks
    Checks --> DB
    DB --> API --> UI
    UI -. create local run .-> Evaluate
```

## What Works Today

- Deterministic local corpus seeded from portfolio reliability boundaries.
- Retrieval runs comparing keyword, hybrid, and regression scenarios.
- Live `POST /api/runs/evaluate` endpoint that computes a new keyword-overlap retrieval run against the current corpus.
- Citation recall, precision, answer support, and regression counts.
- FastAPI JSON API and polished browser dashboard with a local evaluation control.
- No paid APIs, provider SDKs, hosted vector database, or background workers required.

## Quick Start

```bash
uv run --extra dev pytest
uv run rag-reliability-workbench
```

Open `http://127.0.0.1:8040`, then click **Run evaluation** to create a new deterministic retrieval run.

## API Surface

- `GET /api/health`
- `GET /api/summary`
- `POST /api/demo/reset`
- `GET /api/corpus`
- `GET /api/runs`
- `POST /api/runs/evaluate`
- `GET /api/runs/{run_id}`

## Local Evaluation Example

```bash
curl -X POST http://127.0.0.1:8040/api/runs/evaluate \
  -H 'content-type: application/json' \
  -d '{"id":"run_review_local","label":"review local retriever","top_k":2}'
```

The endpoint ranks the seeded chunks with a deterministic keyword-overlap scorer, stores retrieved evidence and answer checks in SQLite, and returns the new `RunDetail`.

## Current Limits

This is a portfolio reliability workbench, not a production vector database. The local retriever is deterministic and intentionally simple so scoring and screenshots stay reproducible in CI. It does not call remote embedding APIs, LLM judges, or hosted vector stores.
