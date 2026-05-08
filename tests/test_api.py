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


def test_evaluate_run_creates_local_retrieval_result(tmp_path):
    c = client(tmp_path)
    response = c.post(
        "/api/runs/evaluate",
        json={
            "id": "run_local_test",
            "label": "local keyword smoke",
            "retriever": "local_keyword_overlap_v2",
            "top_k": 2,
            "notes": "Created by API test.",
        },
    )
    assert response.status_code == 200
    detail = response.json()
    assert detail["run"]["id"] == "run_local_test"
    assert detail["run"]["top_k"] == 2
    assert len(detail["retrieved_chunks"]) == 8
    assert len(detail["answer_checks"]) == 4
    assert c.get("/api/summary").json()["run_count"] == 4


def test_evaluate_run_replaces_existing_id(tmp_path):
    c = client(tmp_path)
    payload = {"id": "run_replace", "label": "first", "top_k": 1}
    assert c.post("/api/runs/evaluate", json=payload).status_code == 200
    payload["label"] = "second"
    payload["top_k"] = 2
    second = c.post("/api/runs/evaluate", json=payload).json()
    assert second["run"]["label"] == "second"
    assert len(second["retrieved_chunks"]) == 8
    assert c.get("/api/summary").json()["run_count"] == 4


def test_evaluate_run_rejects_bad_top_k(tmp_path):
    c = client(tmp_path)
    assert c.post("/api/runs/evaluate", json={"top_k": 0}).status_code == 422
