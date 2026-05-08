from __future__ import annotations

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from rag_reliability_workbench.api import router as api_router
from rag_reliability_workbench.config import Settings
from rag_reliability_workbench.repository import ReliabilityRepository
from rag_reliability_workbench.web import ASSET_ROOT
from rag_reliability_workbench.web import router as web_router


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    repository = ReliabilityRepository(settings.database_path)
    repository.ensure_seeded()
    app = FastAPI(title="RAG Reliability Workbench", version="0.1.0")
    app.state.repository = repository
    app.mount("/static", StaticFiles(directory=ASSET_ROOT), name="static")
    app.include_router(web_router)
    app.include_router(api_router)
    return app


app = create_app()


def run() -> None:
    import uvicorn

    uvicorn.run("rag_reliability_workbench.main:app", host="127.0.0.1", port=8040, reload=False)
