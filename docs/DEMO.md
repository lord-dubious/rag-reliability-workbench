# Demo Guide

1. Run `uv run rag-reliability-workbench`.
2. Open `http://127.0.0.1:8040`.
3. Compare `keyword baseline`, `hybrid candidate`, and `chunking regression`.
4. Open the regression run and explain why two answer checks lost citation support.
5. Click **Run evaluation** to create a fresh deterministic local retrieval run from the dashboard.

## Run the Evaluator by API

```bash
curl -X POST http://127.0.0.1:8040/api/runs/evaluate \
  -H 'content-type: application/json' \
  -d '{"id":"run_demo_review","label":"demo local retriever","top_k":2}'
```

The response includes the `RetrievalRun`, retrieved evidence rows, and answer checks that were persisted to SQLite.

## Talking Points

- Citation recall and answer support are separated.
- The dashboard highlights regressions, not just average scores.
- The live evaluator is local and deterministic: no hosted vector database, embedding API, or LLM judge is required.
- The scoring logic is intentionally small enough to inspect in a code review.
