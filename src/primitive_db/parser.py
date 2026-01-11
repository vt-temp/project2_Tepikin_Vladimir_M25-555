#!/usr/bin/env python3

from __future__ import annotations

import re
from typing import Any


_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def parse_scalar(value_str: str) -> Any:
    """Parse a scalar value.

    Rules (per spec simplification):
    - strings must be quoted with double quotes
    - ints are digits (optionally signed)
    - bools are true/false (case-insensitive)
    """

    s = value_str.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1]

    low = s.lower()
    if low == "true":
        return True
    if low == "false":
        return False

    if re.fullmatch(r"[-+]?\d+", s):
        return int(s)

    raise ValueError(f"Некорректное значение: {value_str}. Попробуйте снова.")


def _split_comma_separated_preserving_quotes(text: str) -> list[str]:
    """Split by commas, but keep quoted substrings intact.

    Unlike csv.reader, this keeps the surrounding quotes in each item
    so downstream parsing (parse_scalar) can reliably distinguish strings.
    """

    s = text.strip()
    if s == "":
        return [""]

    parts: list[str] = []
    buf: list[str] = []
    in_quotes = False
    escaped = False

    for ch in s:
        if escaped:
            buf.append(ch)
            escaped = False
            continue

        if in_quotes and ch == "\\":
            buf.append(ch)
            escaped = True
            continue

        if ch == '"':
            in_quotes = not in_quotes
            buf.append(ch)
            continue

        if ch == "," and not in_quotes:
            parts.append("".join(buf).strip())
            buf = []
            continue

        buf.append(ch)

    if in_quotes:
        raise ValueError(f"Некорректное значение: {text}. Попробуйте снова.")

    parts.append("".join(buf).strip())
    return parts


def parse_values_list(values_text: str) -> list[Any]:
    """Parse text inside values(...).

    Example: '"Sergei", 28, true' -> ["Sergei", 28, True]
    """

    items = _split_comma_separated_preserving_quotes(values_text.strip())
    if items == [""]:
        return []
    return [parse_scalar(item) for item in items]


def parse_where_clause(where_text: str) -> dict[str, Any]:
    """Parse WHERE clause like: 'age = 28' -> {'age': 28}."""

    m = re.fullmatch(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+?)\s*", where_text)
    if not m:
        raise ValueError(f"Некорректное значение: {where_text}. Попробуйте снова.")

    col = m.group(1)
    value_raw = m.group(2)
    if not _IDENT_RE.fullmatch(col):
        raise ValueError(f"Некорректное значение: {where_text}. Попробуйте снова.")

    return {col: parse_scalar(value_raw)}


def parse_set_clause(set_text: str) -> dict[str, Any]:
    """Parse SET clause like: 'age = 29, is_active = false'."""

    assignments = _split_comma_separated_preserving_quotes(set_text.strip())
    result: dict[str, Any] = {}
    for part in assignments:
        m = re.fullmatch(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+?)\s*", part)
        if not m:
            raise ValueError(f"Некорректное значение: {set_text}. Попробуйте снова.")
        col = m.group(1)
        if not _IDENT_RE.fullmatch(col):
            raise ValueError(f"Некорректное значение: {set_text}. Попробуйте снова.")
        result[col] = parse_scalar(m.group(2))
    return result
