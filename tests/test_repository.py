from rag_reliability_workbench.repository import ReliabilityRepository


def test_seed_is_idempotent(tmp_path):
    repo = ReliabilityRepository(tmp_path / "test.sqlite3")
    repo.ensure_seeded()
    repo.ensure_seeded()
    assert repo.summary().run_count == 3
    assert repo.summary().average_answer_score > 0.7


def test_regression_run_contains_failed_support(tmp_path):
    repo = ReliabilityRepository(tmp_path / "test.sqlite3")
    repo.reset_demo_data()
    detail = repo.run_detail("run_chunk_regression")
    assert detail is not None
    assert detail.run.regressions == 2
    assert any(not check.supported for check in detail.answer_checks)


def test_evaluate_run_persists_computed_retrieval(tmp_path):
    from rag_reliability_workbench.models import RetrievalRunRequest

    repo = ReliabilityRepository(tmp_path / "test.sqlite3")
    repo.reset_demo_data()
    detail = repo.evaluate(
        RetrievalRunRequest(id="run_repo_eval", label="repo eval", top_k=2, notes="test run")
    )
    assert detail.run.id == "run_repo_eval"
    assert detail.run.status == "completed"
    assert len(detail.retrieved_chunks) == 8
    assert all(row.run_id == "run_repo_eval" for row in detail.answer_checks)
    assert repo.run_detail("run_repo_eval") == detail


def test_evaluate_run_replaces_child_rows(tmp_path):
    from rag_reliability_workbench.models import RetrievalRunRequest

    repo = ReliabilityRepository(tmp_path / "test.sqlite3")
    repo.reset_demo_data()
    repo.evaluate(RetrievalRunRequest(id="run_replace", top_k=1))
    detail = repo.evaluate(RetrievalRunRequest(id="run_replace", top_k=3))
    assert detail.run.top_k == 3
    assert len(detail.retrieved_chunks) == 12
    assert repo.summary().run_count == 4
