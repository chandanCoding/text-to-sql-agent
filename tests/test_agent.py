import sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from text_to_sql import TextToSQLAgent, enforce_readonly, GuardrailError


def _db():
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE trades (id INTEGER, jurisdiction TEXT, notional REAL, status TEXT)")
    c.executemany("INSERT INTO trades VALUES (?,?,?,?)",
                  [(1, "EU", 100, "ACK"), (2, "UK", 200, "NACK"), (3, "EU", 300, "ACK")])
    c.commit()
    return c


def test_count():
    r = TextToSQLAgent(_db()).ask("how many trades are there?")
    assert r.error is None and r.rows[0][0] == 3


def test_group_by_aggregate():
    r = TextToSQLAgent(_db()).ask("total notional by jurisdiction")
    assert "GROUP BY" in r.sql and r.error is None
    assert dict(r.rows)["EU"] == 400


def test_filter():
    r = TextToSQLAgent(_db()).ask("list trades where status is NACK")
    assert len(r.rows) == 1 and all(row[-1] == "NACK" for row in r.rows)


def test_guardrail_blocks_write():
    for bad in ["DELETE FROM trades", "DROP TABLE trades", "SELECT 1; DROP TABLE t"]:
        try:
            enforce_readonly(bad); assert False, bad
        except GuardrailError:
            pass


def test_guardrail_adds_limit():
    assert "LIMIT" in enforce_readonly("SELECT * FROM trades")
