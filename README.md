# RAG Reliability Workbench

Local-first dashboard for measuring RAG retrieval quality, citation coverage, answer support, and regression risk against deterministic portfolio documents.

![RAG Reliability Workbench dashboard](docs/assets/dashboard.png)

## Architecture

```mermaid
flowchart TB
    subgraph Corpus[Local corpus]
        Docs[Portfolio documents]
        Chunks[Deterministic chunks]
        Questions[Reliability questions]
    end
    subgraph Scoring[Retrieval quality checks]
        Retrieved[Retrieved chunks]
        Answers[Answer support checks]
        Metrics[Citation recall and regressions]
    end
    subgraph App[FastAPI workbench]
        API[/api summary, corpus, runs/]
        UI[Browser dashboard]
        DB[(SQLite)]
    end
    Docs --> Chunks --> Questions
    Questions --> Retrieved --> Answers --> Metrics
    Metrics --> DB
    DB --> API --> UI
```

## What Works Today

- Deterministic local corpus seeded from portfolio reliability boundaries.
- Retrieval runs comparing keyword, hybrid, and regression scenarios.
- Citation recall, precision, answer support, and regression counts.
- FastAPI JSON API and polished browser dashboard.
- No paid APIs, provider SDKs, or hosted vector database required.

## Quick Start

```bash
uv run --extra dev pytest
uv run rag-reliability-workbench
```

Open `http://127.0.0.1:8040`.

## API Surface

- `GET /api/health`
- `GET /api/summary`
- `POST /api/demo/reset`
- `GET /api/corpus`
- `GET /api/runs`
- `GET /api/runs/{run_id}`

## Current Limits

This is a portfolio reliability workbench, not a production vector database. The retrievers are deterministic fixtures so scoring and screenshots stay reproducible in CI.
