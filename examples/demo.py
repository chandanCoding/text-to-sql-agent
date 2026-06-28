"""NL→SQL over an in-memory trades database — runs fully offline."""
from __future__ import annotations
import sqlite3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from text_to_sql import TextToSQLAgent


def seed() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE trades (id INTEGER, jurisdiction TEXT, regime TEXT, notional REAL, status TEXT)")
    rows = [
        (1, "EU", "EMIR", 1_000_000, "ACK"), (2, "UK", "MiFID", 500_000, "NACK"),
        (3, "EU", "EMIR", 750_000, "ACK"), (4, "US", "CFTC", 2_000_000, "ACK"),
        (5, "UK", "SFTR", 300_000, "NACK"),
    ]
    conn.executemany("INSERT INTO trades VALUES (?,?,?,?,?)", rows)
    conn.commit()
    return conn


def main() -> None:
    agent = TextToSQLAgent(seed())
    for q in ["how many trades are there?",
              "total notional by jurisdiction",
              "list trades where status is NACK",
              "average notional"]:
        r = agent.ask(q)
        print("Q:", q)
        print("  SQL :", r.sql)
        print("  rows:", r.rows[:5], f"(attempt {r.attempts})")
        print()


if __name__ == "__main__":
    main()
