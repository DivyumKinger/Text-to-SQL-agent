"""Deterministic SQL safety guardrails and read-only SQLite execution."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any

from db import DEFAULT_DB_PATH

FORBIDDEN_KEYWORDS = (
    "DROP",
    "DELETE",
    "UPDATE",
    "INSERT",
    "ALTER",
    "ATTACH",
    "PRAGMA",
    "VACUUM",
    "REPLACE",
    "CREATE",
    "DETACH",
    "REINDEX",
)

_FORBIDDEN_PATTERN = re.compile(
    r"\b(" + "|".join(FORBIDDEN_KEYWORDS) + r")\b",
    flags=re.IGNORECASE,
)
_STRING_LITERAL_PATTERN = re.compile(r"'(?:''|[^'])*'")
_LINE_COMMENT_PATTERN = re.compile(r"--[^\r\n]*")
_BLOCK_COMMENT_PATTERN = re.compile(r"/\*.*?\*/", flags=re.DOTALL)


class SQLGuardrailError(ValueError):
    """Raised when a SQL query violates read-only safety rules."""


def _strip_string_literals(sql: str) -> str:
    """Replace single-quoted string literals so keyword/semicolon checks ignore data values."""
    return _STRING_LITERAL_PATTERN.sub("''", sql)


def validate_sql(sql: str) -> str:
    """Validate that SQL is a single read-only SELECT or WITH...SELECT statement.

    Returns the normalized SQL string (with at most one trailing semicolon removed)
    or raises SQLGuardrailError if any safety rule is violated.
    """
    if not sql or not sql.strip():
        raise SQLGuardrailError("Blocked: empty SQL query.")

    cleaned = sql.strip()

    # Allow a single optional trailing semicolon, then forbid any remaining semicolons.
    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()

    if not cleaned:
        raise SQLGuardrailError("Blocked: empty SQL query.")

    unquoted = _strip_string_literals(cleaned)

    # Reject SQL comments to prevent obfuscated payloads.
    if _LINE_COMMENT_PATTERN.search(unquoted) or _BLOCK_COMMENT_PATTERN.search(unquoted):
        raise SQLGuardrailError("Blocked: SQL comments are not permitted.")

    if ";" in unquoted:
        raise SQLGuardrailError("Blocked: stacked queries (';') are not permitted.")

    # Must start with SELECT or WITH.
    first_token_match = re.match(r"^\s*([A-Za-z_]+)\b", unquoted)
    if not first_token_match:
        raise SQLGuardrailError("Blocked: query must start with SELECT or WITH.")

    first_token = first_token_match.group(1).upper()
    if first_token not in {"SELECT", "WITH"}:
        raise SQLGuardrailError(
            f"Blocked: only SELECT or WITH...SELECT queries are allowed (got '{first_token}')."
        )

    if first_token == "WITH" and not re.search(r"\bSELECT\b", unquoted, flags=re.IGNORECASE):
        raise SQLGuardrailError("Blocked: WITH clause must contain a SELECT statement.")

    forbidden_match = _FORBIDDEN_PATTERN.search(unquoted)
    if forbidden_match:
        keyword = forbidden_match.group(1).upper()
        raise SQLGuardrailError(f"Blocked: forbidden SQL keyword '{keyword}' detected.")

    return cleaned


def execute_read_only_query(
    sql: str,
    db_path: str | Path = DEFAULT_DB_PATH,
    max_rows: int = 50,
) -> list[dict[str, Any]]:
    """Validate SQL and execute it against SQLite in read-only URI mode."""
    validated_sql = validate_sql(sql)
    resolved_path = Path(db_path).resolve()

    if not resolved_path.exists():
        raise FileNotFoundError(f"Database not found at {resolved_path}")

    uri = f"file:{resolved_path}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    try:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(validated_sql)
        rows = cursor.fetchmany(max_rows)
        return [dict(row) for row in rows]
    finally:
        conn.close()
