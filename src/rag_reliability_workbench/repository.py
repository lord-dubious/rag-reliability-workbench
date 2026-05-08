from __future__ import annotations

import json
import re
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
    RetrievalRunRequest,
    RetrievedChunk,
    RunDetail,
    RunStatus,
    utcnow,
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

    def evaluate(self, payload: RetrievalRunRequest) -> RunDetail:
        self.ensure_seeded()
        chunks = self._load_all("chunks", Chunk)
        questions = self._load_all("questions", Question)
        run_id = payload.id or f"run_local_eval_{utcnow().strftime('%Y%m%d%H%M%S')}"

        retrieved_rows: list[RetrievedChunk] = []
        answer_rows: list[AnswerCheck] = []
        total_latency = 0
        regression_count = 0

        for question in questions:
            ranked = self._rank_chunks(question, chunks)[: payload.top_k]
            expected = set(question.expected_chunk_ids)
            matched_expected = bool(ranked and ranked[0][0].id in expected)
            citation_hits = sum(1 for chunk, _score in ranked if chunk.id in expected)
            citation_recall = citation_hits / len(expected) if expected else 1.0
            citation_precision = citation_hits / len(ranked) if ranked else 0.0
            answer_score = round((citation_recall * 0.7) + (citation_precision * 0.3), 3)
            supported = matched_expected and citation_recall > 0
            if not supported:
                regression_count += 1
            total_latency += 80 + (len(chunks) * 12) + (payload.top_k * 6)

            for rank, (chunk, score) in enumerate(ranked, start=1):
                retrieved_rows.append(
                    RetrievedChunk(
                        id=f"retrieved_{run_id}_{question.id}_{rank}",
                        run_id=run_id,
                        question_id=question.id,
                        chunk_id=chunk.id,
                        rank=rank,
                        score=score,
                        citation_used=chunk.id in expected,
                    )
                )

            answer_rows.append(
                AnswerCheck(
                    id=f"answer_{run_id}_{question.id}",
                    run_id=run_id,
                    question_id=question.id,
                    answer=question.expected_answer
                    if supported
                    else "The local retriever did not surface the expected supporting chunk.",
                    supported=supported,
                    citation_precision=round(citation_precision, 3),
                    citation_recall=round(citation_recall, 3),
                    answer_score=answer_score,
                    failure_reason=""
                    if supported
                    else "Top ranked evidence missed the expected citation.",
                )
            )

        average_score = (
            round(sum(row.answer_score for row in answer_rows) / len(answer_rows), 3)
            if answer_rows
            else 0.0
        )
        run = RetrievalRun(
            id=run_id,
            label=payload.label,
            retriever=payload.retriever,
            status=RunStatus.REGRESSED if regression_count else RunStatus.COMPLETED,
            created_at=utcnow(),
            top_k=payload.top_k,
            latency_ms=total_latency,
            score=average_score,
            regressions=regression_count,
            notes=payload.notes,
        )

        with self._connect() as conn:
            conn.execute("DELETE FROM runs WHERE id = ?", (run_id,))
            conn.execute(
                "DELETE FROM retrieved_chunks WHERE json_extract(payload, '$.run_id') = ?",
                (run_id,),
            )
            conn.execute(
                "DELETE FROM answer_checks WHERE json_extract(payload, '$.run_id') = ?", (run_id,)
            )
            self._insert_many(conn, "runs", [run])
            self._insert_many(conn, "retrieved_chunks", retrieved_rows)
            self._insert_many(conn, "answer_checks", answer_rows)

        return RunDetail(run=run, retrieved_chunks=retrieved_rows, answer_checks=answer_rows)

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

    def _rank_chunks(self, question: Question, chunks: list[Chunk]) -> list[tuple[Chunk, float]]:
        question_terms = self._keywords(question.prompt + " " + " ".join(question.tags))
        ranked: list[tuple[Chunk, float]] = []
        for chunk in chunks:
            chunk_terms = self._keywords(chunk.heading + " " + chunk.text)
            overlap = question_terms & chunk_terms
            score = round((len(overlap) / max(len(question_terms), 1)) + (0.05 * len(overlap)), 3)
            ranked.append((chunk, score))
        return sorted(ranked, key=lambda item: (-item[1], item[0].id))

    def _keywords(self, value: str) -> set[str]:
        stopwords = {
            "a",
            "and",
            "are",
            "as",
            "be",
            "before",
            "can",
            "does",
            "how",
            "include",
            "is",
            "it",
            "no",
            "or",
            "should",
            "the",
            "they",
            "to",
            "what",
            "with",
        }
        return {
            token
            for token in re.findall(r"[a-z0-9]+", value.lower())
            if len(token) > 2 and token not in stopwords
        }

    def _load_one(self, table: str, row_id: str, model: type[ModelT]) -> ModelT | None:
        with self._connect() as conn:
            row = conn.execute(f"SELECT payload FROM {table} WHERE id = ?", (row_id,)).fetchone()
        return model.model_validate(json.loads(row["payload"])) if row else None

    def _load_all(self, table: str, model: type[ModelT]) -> list[ModelT]:
        with self._connect() as conn:
            rows = conn.execute(f"SELECT payload FROM {table} ORDER BY id").fetchall()
        return [model.model_validate(json.loads(row["payload"])) for row in rows]
