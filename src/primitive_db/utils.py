#!/usr/bin/env python3
"""Вспомогательные функции для хранения метаданных и данных таблиц."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..decorators import return_default_on
from .constants import DATA_DIR, table_data_path


def _data_dir() -> Path:
    """Вернуть директорию, где хранятся JSON-файлы таблиц."""
    return DATA_DIR


@return_default_on(FileNotFoundError, default_factory=dict)
def load_metadata(filepath: str) -> dict:
    """Загрузить метаданные из JSON-файла. Возвращает {} если файл не найден."""
    p = Path(filepath)
    with p.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_metadata(filepath: str, data: Any) -> None:
    """Сохранить метаданные в JSON-файл (красиво отформатированные)."""
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


@return_default_on(FileNotFoundError, default_factory=list)
def load_table_data(table_name: str) -> list[dict[str, Any]]:
    """Загружает строки таблицы из data/<table_name>.json.

    Если файл отсутствует, возвращает пустой список.
    """

    filepath = table_data_path(table_name)

    with filepath.open("r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, list):
        raise ValueError(f"Некорректные данные таблицы: {table_name}.json")
    return data


def save_table_data(table_name: str, data: list[dict[str, Any]]) -> None:
    """Сохраняет строки таблицы в data/<table_name>.json."""

    _data_dir().mkdir(parents=True, exist_ok=True)
    filepath = table_data_path(table_name)
    with filepath.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
