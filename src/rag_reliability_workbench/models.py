from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


def utcnow() -> datetime:
    return datetime.now(tz=UTC)


class RunStatus(StrEnum):
    COMPLETED = "completed"
    REGRESSED = "regressed"
    FAILED = "failed"


class CorpusDomain(StrEnum):
    SECURITY = "security"
    DATA = "data"
    OPERATIONS = "operations"


class Document(BaseModel):
    id: str
    title: str
    domain: CorpusDomain
    source: str
    text: str
    tags: list[str] = Field(default_factory=list)


class Chunk(BaseModel):
    id: str
    document_id: str
    heading: str
    text: str
    token_count: int


class Question(BaseModel):
    id: str
    prompt: str
    expected_answer: str
    expected_chunk_ids: list[str]
    difficulty: str
    tags: list[str] = Field(default_factory=list)


class RetrievalRun(BaseModel):
    id: str
    label: str
    retriever: str
    status: RunStatus
    created_at: datetime = Field(default_factory=utcnow)
    top_k: int
    latency_ms: int
    score: float
    regressions: int = 0
    notes: str = ""


class RetrievalRunRequest(BaseModel):
    id: str | None = None
    label: str = "local keyword evaluation"
    retriever: str = "local_keyword_overlap_v2"
    top_k: int = Field(default=2, ge=1, le=5)
    notes: str = "Computed locally from the seeded corpus and reliability questions."


class RetrievedChunk(BaseModel):
    id: str
    run_id: str
    question_id: str
    chunk_id: str
    rank: int
    score: float
    citation_used: bool


class AnswerCheck(BaseModel):
    id: str
    run_id: str
    question_id: str
    answer: str
    supported: bool
    citation_precision: float
    citation_recall: float
    answer_score: float
    failure_reason: str = ""


class RunDetail(BaseModel):
    run: RetrievalRun
    retrieved_chunks: list[RetrievedChunk]
    answer_checks: list[AnswerCheck]


class DashboardSummary(BaseModel):
    document_count: int
    chunk_count: int
    question_count: int
    run_count: int
    average_answer_score: float
    average_citation_recall: float
    regression_count: int


class CorpusDetail(BaseModel):
    documents: list[Document]
    chunks: list[Chunk]
    questions: list[Question]


class ReliabilitySlice(BaseModel):
    label: str
    value: float
    metadata: dict[str, Any] = Field(default_factory=dict)
