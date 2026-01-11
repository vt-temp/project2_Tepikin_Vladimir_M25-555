#!/usr/bin/env python3

from __future__ import annotations

from pathlib import Path

# --- Paths / storage layout ---
PACKAGE_DIR: Path = Path(__file__).resolve().parent
DB_META_FILENAME: str = "db_meta.json"
DATA_DIRNAME: str = "data"
TABLE_FILE_SUFFIX: str = ".json"

DB_META_PATH: Path = PACKAGE_DIR / DB_META_FILENAME
DATA_DIR: Path = PACKAGE_DIR / DATA_DIRNAME


def table_data_path(table_name: str) -> Path:
    """Вернуть путь к файлу данных таблицы.

    Формат: data/<table_name>.json.
    """
    return DATA_DIR / f"{table_name}{TABLE_FILE_SUFFIX}"


# --- Data types / schema ---
TYPE_INT: str = "int"
TYPE_STR: str = "str"
TYPE_BOOL: str = "bool"
ALLOWED_TYPES: frozenset[str] = frozenset({TYPE_INT, TYPE_STR, TYPE_BOOL})

ID_COLUMN_NAME: str = "ID"
ID_COLUMN_TYPE: str = TYPE_INT
