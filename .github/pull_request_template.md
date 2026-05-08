## Summary
- 

## Verification
- [ ] `uv run --extra dev ruff check src tests`
- [ ] `uv run --extra dev ruff format --check src tests`
- [ ] `uv run python -m compileall -q src tests`
- [ ] `uv run --extra dev pytest tests/ --cov=rag_reliability_workbench --cov-report=term-missing`

## Review Notes
- Are retrieval/citation metrics deterministic and explainable?
- Are local demo limits and non-production boundaries clear?
