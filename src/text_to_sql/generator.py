"""NL→SQL generators. Offline heuristic default; pluggable LLM generator."""
from __future__ import annotations
import re
from typing import Protocol

from .schema import Schema


class SQLGenerator(Protocol):
    def generate(self, question: str, schema: Schema, hint: str = "") -> str: ...


class HeuristicGenerator:
    """Deterministic NL→SQL for common analytic intents (count / list / aggregate).

    Covers the demo + tests offline; swap in `LLMGenerator` for open-domain questions.
    """

    def generate(self, question: str, schema: Schema, hint: str = "") -> str:
        q = question.lower()
        self._original = question
        table = self._pick_table(q, schema)
        cols = schema.tables[table].column_names

        # aggregate: "total/sum of X by Y"
        m = re.search(r"(total|sum|average|avg) (?:of )?(\w+)(?: (?:by|per) (\w+))?", q)
        if m:
            fn = "AVG" if m.group(1) in ("average", "avg") else "SUM"
            measure = self._match_col(m.group(2), cols) or cols[-1]
            if m.group(3):
                dim = self._match_col(m.group(3), cols) or cols[0]
                return f"SELECT {dim}, {fn}({measure}) AS value FROM {table} GROUP BY {dim} ORDER BY value DESC"
            return f"SELECT {fn}({measure}) AS value FROM {table}"

        # count: "how many ..."
        if "how many" in q or q.startswith("count"):
            where = self._where(q, table, schema)
            return f"SELECT COUNT(*) AS n FROM {table}{where}"

        # default: list with optional filter
        where = self._where(q, table, schema)
        return f"SELECT * FROM {table}{where}"

    @staticmethod
    def _pick_table(q: str, schema: Schema) -> str:
        for name in schema.tables:
            if name.lower() in q or name.rstrip("s").lower() in q:
                return name
        return next(iter(schema.tables))

    @staticmethod
    def _match_col(word: str, cols: list[str]) -> str | None:
        for c in cols:
            if c.lower() == word or c.lower().startswith(word[:4]):
                return c
        return None

    def _where(self, q: str, table: str, schema: Schema) -> str:
        # crude equality filter: "where <col> is/= <value>"
        m = re.search(r"(?:where |with )?(\w+) (?:is|=|equals) ['\"]?(\w+)['\"]?", q)
        if m:
            col = self._match_col(m.group(1), schema.tables[table].column_names)
            if col:
                # match value from the ORIGINAL question to preserve case;
                # COLLATE NOCASE makes the comparison case-insensitive regardless.
                vm = re.search(rf"{re.escape(m.group(1))}\s+(?:is|=|equals)\s+['\"]?(\w+)",
                               getattr(self, "_original", q), re.I)
                value = vm.group(1) if vm else m.group(2)
                return f" WHERE {col} = '{value}' COLLATE NOCASE"
        return ""


class LLMGenerator:
    """Schema-aware NL→SQL using an LLM (lazy OpenAI; needs OPENAI_API_KEY)."""

    def __init__(self, model: str | None = None) -> None:
        import os
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    def generate(self, question: str, schema: Schema, hint: str = "") -> str:
        from openai import OpenAI

        client = OpenAI()
        prompt = (f"Given this SQLite schema:\n{schema.render()}\n\n"
                  f"Write a single read-only SQL SELECT answering: {question}\n"
                  f"{hint}\nReturn only SQL.")
        resp = client.chat.completions.create(
            model=self.model, messages=[{"role": "user", "content": prompt}], temperature=0)
        return resp.choices[0].message.content.strip().strip("`").removeprefix("sql").strip()
