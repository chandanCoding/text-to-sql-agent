# 🗄️ text-to-sql-agent

Schema-aware **natural-language → SQL** with safety rails: read-only guardrails,
single-statement enforcement, automatic `LIMIT`, **sandboxed execution** against
SQLite, and a **self-correction loop** that feeds execution errors back to the
generator. Runs offline with a deterministic heuristic generator; plug in an LLM
for open-domain questions.

## Flow

```
question ─▶ generate SQL ─▶ guardrails (read-only, 1 stmt, LIMIT) ─▶ execute (sqlite)
                ▲                                                        │
                └────────────── self-correct on error ◀─────────────────┘  (≤ max_attempts)
```

## Guardrails
- Only `SELECT` / `WITH` permitted; `INSERT/UPDATE/DELETE/DROP/ALTER/...` rejected.
- Single statement only (blocks stacked `;` injection).
- Auto-adds `LIMIT` to bound result size.

## Quickstart
```bash
python examples/demo.py
```
```python
from text_to_sql import TextToSQLAgent
agent = TextToSQLAgent(conn)                 # any sqlite3 connection
print(agent.ask("total notional by jurisdiction").sql)
```
Use a real model:
```python
from text_to_sql import TextToSQLAgent, LLMGenerator
agent = TextToSQLAgent(conn, generator=LLMGenerator("gpt-4o-mini"))  # OPENAI_API_KEY
```

## Tests
```bash
pip install pytest && pytest -q
```
Covers count/aggregate/filter generation, write-statement blocking, and auto-LIMIT.

## Tech
Python 3.10+ · stdlib `sqlite3` (optional: `openai`, `pytest`)
