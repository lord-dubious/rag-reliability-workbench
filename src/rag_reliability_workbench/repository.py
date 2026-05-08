from __future__ import annotations

import json
import sqlite3
from collections.abc import Sequence
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel

from rag_reliability_workbench import demo_data
from rag_reliability_workbench.models import (
    AnswerCheck,
    Chunk,
    CorpusDetail,
    DashboardSummary,
    Document,
    Question,
    RetrievalRun,
    RetrievedChunk,
    RunDetail,
)

ModelT = TypeVar("ModelT", bound=BaseModel)


class ReliabilityRepository:
    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path

    def _connect(self) -> sqlite3.Connection:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.database_path)
        conn.row_factory = sqlite3.Row
        return conn

    def initialize(self) -> None:
        with self._connect() as conn:
            for table in [
                "documents",
                "chunks",
                "questions",
                "runs",
                "retrieved_chunks",
                "answer_checks",
            ]:
                conn.execute(
                    f"CREATE TABLE IF NOT EXISTS {table} (id TEXT PRIMARY KEY, payload TEXT NOT NULL)"
                )

    def reset_demo_data(self) -> None:
        self.initialize()
        with self._connect() as conn:
            for table in [
                "answer_checks",
                "retrieved_chunks",
                "runs",
                "questions",
                "chunks",
                "documents",
            ]:
                conn.execute(f"DELETE FROM {table}")
            self._insert_many(conn, "documents", demo_data.demo_documents())
            self._insert_many(conn, "chunks", demo_data.demo_chunks())
            self._insert_many(conn, "questions", demo_data.demo_questions())
            self._insert_many(conn, "runs", demo_data.demo_runs())
            self._insert_many(conn, "retrieved_chunks", demo_data.demo_retrieved_chunks())
            self._insert_many(conn, "answer_checks", demo_data.demo_answer_checks())

    def ensure_seeded(self) -> None:
        self.initialize()
        with self._connect() as conn:
            if conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0] == 0:
                self.reset_demo_data()

    def corpus_detail(self) -> CorpusDetail:
        return CorpusDetail(
            documents=self._load_all("documents", Document),
            chunks=self._load_all("chunks", Chunk),
            questions=self._load_all("questions", Question),
        )

    def list_runs(self) -> list[RetrievalRun]:
        return sorted(self._load_all("runs", RetrievalRun), key=lambda run: run.created_at)

    def run_detail(self, run_id: str) -> RunDetail | None:
        run = self._load_one("runs", run_id, RetrievalRun)
        if run is None:
            return None
        return RunDetail(
            run=run,
            retrieved_chunks=[
                row
                for row in self._load_all("retrieved_chunks", RetrievedChunk)
                if row.run_id == run_id
            ],
            answer_checks=[
                row for row in self._load_all("answer_checks", AnswerCheck) if row.run_id == run_id
            ],
        )

    def summary(self) -> DashboardSummary:
        docs = self._load_all("documents", Document)
        chunks = self._load_all("chunks", Chunk)
        questions = self._load_all("questions", Question)
        runs = self._load_all("runs", RetrievalRun)
        checks = self._load_all("answer_checks", AnswerCheck)
        avg_score = round(sum(c.answer_score for c in checks) / len(checks), 3) if checks else 0.0
        avg_recall = (
            round(sum(c.citation_recall for c in checks) / len(checks), 3) if checks else 0.0
        )
        return DashboardSummary(
            document_count=len(docs),
            chunk_count=len(chunks),
            question_count=len(questions),
            run_count=len(runs),
            average_answer_score=avg_score,
            average_citation_recall=avg_recall,
            regression_count=sum(run.regressions for run in runs),
        )

    def _insert_many(self, conn: sqlite3.Connection, table: str, rows: Sequence[BaseModel]) -> None:
        conn.executemany(
            f"INSERT INTO {table} (id, payload) VALUES (?, ?)",
            [(str(row.model_dump()["id"]), row.model_dump_json()) for row in rows],
        )

    def _load_one(self, table: str, row_id: str, model: type[ModelT]) -> ModelT | None:
        with self._connect() as conn:
            row = conn.execute(f"SELECT payload FROM {table} WHERE id = ?", (row_id,)).fetchone()
        return model.model_validate(json.loads(row["payload"])) if row else None

    def _load_all(self, table: str, model: type[ModelT]) -> list[ModelT]:
        with self._connect() as conn:
            rows = conn.execute(f"SELECT payload FROM {table} ORDER BY id").fetchall()
        return [model.model_validate(json.loads(row["payload"])) for row in rows]
