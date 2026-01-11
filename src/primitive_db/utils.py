#!/usr/bin/env python3
"""Вспомогательные функции для хранения метаданных и данных таблиц."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _data_dir() -> Path:
    return Path(__file__).resolve().parent / "data"


def load_metadata(filepath: str) -> dict:
    """Загрузить метаданные из JSON-файла. Возвращает {} если файл не найден."""
    try:
        p = Path(filepath)
        with p.open("r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def save_metadata(filepath: str, data: Any) -> None:
    """Сохранить метаданные в JSON-файл (красиво отформатированные)."""
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_table_data(table_name: str) -> list[dict[str, Any]]:
    """Загружает строки таблицы из data/<table_name>.json.

    Если файл отсутствует, возвращает пустой список.
    """

    filepath = _data_dir() / f"{table_name}.json"
    try:
        with filepath.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return []

    if not isinstance(data, list):
        raise ValueError(f"Некорректные данные таблицы: {table_name}.json")
    return data


def save_table_data(table_name: str, data: list[dict[str, Any]]) -> None:
    """Сохраняет строки таблицы в data/<table_name>.json."""

    _data_dir().mkdir(parents=True, exist_ok=True)
    filepath = _data_dir() / f"{table_name}.json"
    with filepath.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
