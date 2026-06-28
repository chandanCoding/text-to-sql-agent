"""SQL guardrails: enforce read-only, single-statement, bounded queries."""
from __future__ import annotations
import re

_FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|truncate|"
                        r"attach|pragma|replace|grant|revoke)\b", re.I)


class GuardrailError(Exception):
    pass


def enforce_readonly(sql: str, *, max_rows: int = 100) -> str:
    """Validate a query is a single read-only SELECT and add a LIMIT if missing."""
    cleaned = sql.strip().rstrip(";").strip()
    if ";" in cleaned:
        raise GuardrailError("multiple statements are not allowed")
    if not re.match(r"(?is)^\s*(select|with)\b", cleaned):
        raise GuardrailError("only SELECT/WITH queries are permitted")
    if _FORBIDDEN.search(cleaned):
        raise GuardrailError("query contains a forbidden (write/DDL) keyword")
    if not re.search(r"(?is)\blimit\s+\d+\s*$", cleaned):
        cleaned += f" LIMIT {max_rows}"
    return cleaned
