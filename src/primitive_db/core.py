#!/usr/bin/env python3
"""Ядро логики управления таблицами."""
from typing import Dict, List


ALLOWED_TYPES = {"int", "str", "bool"}


def _normalize_columns(columns: List[str]) -> List[Dict[str, str]]:
    """Преобразует список строк вида 'name:str' в список словарей.

    Ожидает корректный формат; здесь не проверяет повторы имён столбцов.
    """
    result: List[Dict[str, str]] = []
    for col in columns:
        if ":" not in col:
            raise ValueError(f"Некорректное значение: {col}. Попробуйте снова.")
        name, typ = col.split(":", 1)
        name = name.strip()
        typ = typ.strip()
        if not name or not typ:
            raise ValueError(f"Некорректное значение: {col}. Попробуйте снова.")
        if typ not in ALLOWED_TYPES:
            raise ValueError(f"Некорректное значение: {col}. Попробуйте снова.")
        # Игнорируем пользовательский столбец с именем id; ID будет добавлен автоматически
        if name.lower() == "id":
            continue
        result.append({"name": name, "type": typ})
    return result


def create_table(metadata: Dict[str, List[Dict[str, str]]], table_name: str, columns: List[str]) -> Dict:
    """Создаёт схему таблицы и возвращает обновлённые метаданные.

    Автоматически добавляет `ID:int` в начало списка столбцов.
    В случае ошибок возбуждает ValueError с понятным сообщением.
    """
    if table_name in metadata:
        raise ValueError(f'Таблица "{table_name}" уже существует.')

    cols = _normalize_columns(columns)
    # Добавляем ID:int в начало
    schema = [{"name": "ID", "type": "int"}] + cols
    metadata[table_name] = schema
    return metadata


def drop_table(metadata: Dict[str, List[Dict[str, str]]], table_name: str) -> Dict:
    """Drop the table from metadata, or raise ValueError if not found."""
    if table_name not in metadata:
        raise ValueError(f'Таблица "{table_name}" не существует.')
    del metadata[table_name]
    return metadata


def list_tables(metadata: Dict[str, List[Dict[str, str]]]) -> List[str]:
    return list(metadata.keys())
