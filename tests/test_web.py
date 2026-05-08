from fastapi.testclient import TestClient

from rag_reliability_workbench.config import Settings
from rag_reliability_workbench.main import create_app


def test_dashboard_assets(tmp_path):
    c = TestClient(create_app(Settings(database_path=tmp_path / "test.sqlite3")))
    page = c.get("/")
    assert page.status_code == 200
    assert "Retrieval Quality Gate" in page.text
    assert "Evaluate retriever" in page.text
    assert c.get("/static/styles.css").status_code == 200
    script = c.get("/static/app.js")
    assert script.status_code == 200
    assert "/api/summary" in script.text
    assert "/api/runs/evaluate" in script.text
