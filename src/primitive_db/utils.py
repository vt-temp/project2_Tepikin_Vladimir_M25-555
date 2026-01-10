#!/usr/bin/env python3
"""Вспомогательные функции для сохранения и загрузки метаданных."""
from pathlib import Path
import json
from typing import Any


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
