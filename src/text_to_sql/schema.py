"""Lightweight relational schema model + introspection from a sqlite connection."""
from __future__ import annotations
import sqlite3
from dataclasses import dataclass, field


@dataclass
class Column:
    name: str
    type: str


@dataclass
class Table:
    name: str
    columns: list[Column] = field(default_factory=list)

    @property
    def column_names(self) -> list[str]:
        return [c.name for c in self.columns]


@dataclass
class Schema:
    tables: dict[str, Table] = field(default_factory=dict)

    @classmethod
    def from_connection(cls, conn: sqlite3.Connection) -> "Schema":
        schema = cls()
        cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        for (tname,) in cur.fetchall():
            cols = [Column(r[1], r[2]) for r in conn.execute(f"PRAGMA table_info({tname})")]
            schema.tables[tname] = Table(tname, cols)
        return schema

    def render(self) -> str:
        return "\n".join(
            f"TABLE {t.name}({', '.join(f'{c.name} {c.type}' for c in t.columns)})"
            for t in self.tables.values()
        )

    def has_table(self, name: str) -> bool:
        return name in self.tables

    def has_column(self, table: str, column: str) -> bool:
        return self.has_table(table) and column in self.tables[table].column_names
