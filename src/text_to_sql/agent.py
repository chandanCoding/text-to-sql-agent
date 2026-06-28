"""Text-to-SQL agent: generate → guardrail → execute, with a self-correction loop."""
from __future__ import annotations
import sqlite3
from dataclasses import dataclass, field
from typing import Any

from .generator import HeuristicGenerator, SQLGenerator
from .guardrails import GuardrailError, enforce_readonly
from .schema import Schema


@dataclass
class SQLResult:
    question: str
    sql: str
    rows: list[tuple]
    columns: list[str]
    attempts: int
    error: str | None = None


@dataclass
class TextToSQLAgent:
    conn: sqlite3.Connection
    generator: SQLGenerator = field(default_factory=HeuristicGenerator)
    max_attempts: int = 3
    max_rows: int = 100

    def __post_init__(self) -> None:
        self.schema = Schema.from_connection(self.conn)

    def ask(self, question: str) -> SQLResult:
        hint = ""
        last_error: str | None = None
        for attempt in range(1, self.max_attempts + 1):
            raw = self.generator.generate(question, self.schema, hint)
            try:
                sql = enforce_readonly(raw, max_rows=self.max_rows)
                cur = self.conn.execute(sql)
                rows = cur.fetchall()
                cols = [d[0] for d in cur.description] if cur.description else []
                return SQLResult(question, sql, rows, cols, attempt)
            except (GuardrailError, sqlite3.Error) as exc:
                last_error = str(exc)
                hint = f"The previous attempt failed with: {exc}. Fix the SQL."
        return SQLResult(question, raw, [], [], self.max_attempts, error=last_error)
