from fastapi.testclient import TestClient

from rag_reliability_workbench.config import Settings
from rag_reliability_workbench.main import create_app


def client(tmp_path):
    return TestClient(create_app(Settings(database_path=tmp_path / "test.sqlite3")))


def test_summary_and_corpus(tmp_path):
    c = client(tmp_path)
    assert c.get("/api/health").json() == {"status": "ok"}
    summary = c.get("/api/summary").json()
    assert summary["document_count"] == 4
    assert summary["question_count"] == 4
    assert summary["run_count"] == 3
    assert summary["regression_count"] == 2
    corpus = c.get("/api/corpus").json()
    assert len(corpus["chunks"]) == 4


def test_run_detail_and_reset(tmp_path):
    c = client(tmp_path)
    runs = c.get("/api/runs").json()
    detail = c.get(f"/api/runs/{runs[0]['id']}").json()
    assert detail["run"]["id"] == runs[0]["id"]
    assert len(detail["answer_checks"]) == 4
    assert c.get("/api/runs/missing").status_code == 404
    assert c.post("/api/demo/reset").json()["run_count"] == 3
