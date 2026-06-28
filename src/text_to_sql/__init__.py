"""text-to-sql-agent — schema-aware NL→SQL with guardrails and self-correction."""
from .agent import SQLResult, TextToSQLAgent
from .generator import HeuristicGenerator, LLMGenerator, SQLGenerator
from .guardrails import GuardrailError, enforce_readonly
from .schema import Column, Schema, Table

__all__ = [
    "TextToSQLAgent", "SQLResult",
    "HeuristicGenerator", "LLMGenerator", "SQLGenerator",
    "enforce_readonly", "GuardrailError",
    "Schema", "Table", "Column",
]
__version__ = "0.1.0"
