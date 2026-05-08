from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from rag_reliability_workbench.models import (
    CorpusDetail,
    DashboardSummary,
    RetrievalRunRequest,
    RunDetail,
)
from rag_reliability_workbench.repository import ReliabilityRepository

router = APIRouter(prefix="/api")


def get_repository(request: Request) -> ReliabilityRepository:
    return request.app.state.repository


RepositoryDep = Annotated[ReliabilityRepository, Depends(get_repository)]


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/summary", response_model=DashboardSummary)
def summary(repository: RepositoryDep) -> DashboardSummary:
    return repository.summary()


@router.post("/demo/reset", response_model=DashboardSummary)
def reset_demo(repository: RepositoryDep) -> DashboardSummary:
    repository.reset_demo_data()
    return repository.summary()


@router.get("/corpus", response_model=CorpusDetail)
def corpus(repository: RepositoryDep) -> CorpusDetail:
    return repository.corpus_detail()


@router.get("/runs")
def runs(repository: RepositoryDep):
    return repository.list_runs()


@router.post("/runs/evaluate", response_model=RunDetail)
def evaluate_run(payload: RetrievalRunRequest, repository: RepositoryDep) -> RunDetail:
    return repository.evaluate(payload)


@router.get("/runs/{run_id}", response_model=RunDetail)
def run_detail(run_id: str, repository: RepositoryDep) -> RunDetail:
    detail = repository.run_detail(run_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return detail
