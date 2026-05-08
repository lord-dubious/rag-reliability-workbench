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
