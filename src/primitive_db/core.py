#!/usr/bin/env python3
"""Ядро логики управления таблицами и данными."""

from __future__ import annotations

from typing import Any, Dict, List

from ..decorators import confirm_action, handle_db_errors

ALLOWED_TYPES = {"int", "str", "bool"}


def _ensure_table_exists(
    metadata: Dict[str, List[Dict[str, str]]],
    table_name: str,
) -> None:
    if table_name not in metadata:
        raise ValueError(f'Таблица "{table_name}" не существует.')


def _schema(
    metadata: Dict[str, List[Dict[str, str]]],
    table_name: str,
) -> List[Dict[str, str]]:
    _ensure_table_exists(metadata, table_name)
    schema = metadata[table_name]
    if not isinstance(schema, list) or not schema:
        raise ValueError(f'Некорректная схема таблицы "{table_name}".')
    return schema


def _schema_map(schema: List[Dict[str, str]]) -> Dict[str, str]:
    result: Dict[str, str] = {}
    for col in schema:
        result[str(col["name"])] = str(col["type"])
    return result


def _coerce_value(value: Any, expected_type: str) -> Any:
    if expected_type == "int":
        if isinstance(value, bool):
            raise ValueError("Ожидался тип int, получен bool")
        if isinstance(value, int):
            return value
        raise ValueError("Ожидался тип int")

    if expected_type == "str":
        if isinstance(value, str):
            return value
        raise ValueError("Ожидался тип str")

    if expected_type == "bool":
        if isinstance(value, bool):
            return value
        raise ValueError("Ожидался тип bool")

    raise ValueError(f"Некорректный тип данных: {expected_type}")


def _match_where(row: Dict[str, Any], where_clause: Dict[str, Any]) -> bool:
    for key, expected in where_clause.items():
        if key not in row:
            return False
        if row.get(key) != expected:
            return False
    return True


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
        # Игнорируем пользовательский столбец с именем id;
        # ID будет добавлен автоматически
        if name.lower() == "id":
            continue
        result.append({"name": name, "type": typ})
    return result


@handle_db_errors
def create_table(
    metadata: Dict[str, List[Dict[str, str]]],
    table_name: str,
    columns: List[str],
) -> Dict:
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


@confirm_action("удаление таблицы")
@handle_db_errors
def drop_table(metadata: Dict[str, List[Dict[str, str]]], table_name: str) -> Dict:
    """Удаляет таблицу из метаданных.

    Если таблица не найдена — возбуждает ValueError.
    """
    if table_name not in metadata:
        raise ValueError(f'Таблица "{table_name}" не существует.')
    del metadata[table_name]
    return metadata


def list_tables(metadata: Dict[str, List[Dict[str, str]]]) -> List[str]:
    return list(metadata.keys())


@handle_db_errors
def insert(
    metadata: Dict[str, List[Dict[str, str]]],
    table_name: str,
    values: List[Any],
    table_data: List[Dict[str, Any]] | None = None,
) -> tuple[List[Dict[str, Any]], int]:
    """Добавляет новую строку в table_data согласно схеме таблицы из metadata.

    Возвращает (обновлённые_данные_таблицы, новый_id).
    """

    schema = _schema(metadata, table_name)
    cols = [c["name"] for c in schema]
    types = _schema_map(schema)

    if not cols or cols[0] != "ID":
        raise ValueError(f'Некорректная схема таблицы "{table_name}": отсутствует ID.')

    expected_value_cols = cols[1:]
    if len(values) != len(expected_value_cols):
        raise ValueError(
            f"Некорректное количество значений: ожидалось {len(expected_value_cols)}"
        )

    data: List[Dict[str, Any]] = list(table_data or [])
    existing_ids = [int(r.get("ID")) for r in data if isinstance(r, dict) and "ID" in r]
    new_id = (max(existing_ids) + 1) if existing_ids else 1

    row: Dict[str, Any] = {"ID": new_id}
    for col_name, raw_value in zip(expected_value_cols, values, strict=True):
        if col_name not in types:
            raise ValueError(f'Некорректная схема таблицы "{table_name}".')
        try:
            row[col_name] = _coerce_value(raw_value, types[col_name])
        except ValueError as e:
            raise ValueError(f"Некорректное значение для {col_name}: {e}")

    data.append(row)
    return data, new_id


@handle_db_errors
def select(
    table_data: List[Dict[str, Any]],
    where_clause: Dict[str, Any] | None = None,
) -> List[Dict[str, Any]]:
    if not where_clause:
        return list(table_data)
    return [
        row
        for row in table_data
        if isinstance(row, dict) and _match_where(row, where_clause)
    ]


@handle_db_errors
def update(
    metadata: Dict[str, List[Dict[str, str]]],
    table_name: str,
    table_data: List[Dict[str, Any]],
    set_clause: Dict[str, Any],
    where_clause: Dict[str, Any],
) -> tuple[List[Dict[str, Any]], List[int]]:
    schema = _schema(metadata, table_name)
    types = _schema_map(schema)

    if not where_clause:
        raise ValueError("Условие where обязательно для update")
    if not set_clause:
        raise ValueError("Условие set обязательно для update")

    for col in set_clause.keys():
        if col == "ID":
            raise ValueError("Нельзя изменять поле ID")
        if col not in types:
            raise ValueError(f"Некорректный столбец: {col}")

    updated_ids: List[int] = []
    new_data: List[Dict[str, Any]] = []
    for row in table_data:
        if not isinstance(row, dict):
            continue
        if _match_where(row, where_clause):
            updated = dict(row)
            for col, raw_value in set_clause.items():
                try:
                    updated[col] = _coerce_value(raw_value, types[col])
                except ValueError as e:
                    raise ValueError(f"Некорректное значение для {col}: {e}")
            if "ID" in updated:
                try:
                    updated_ids.append(int(updated["ID"]))
                except Exception:
                    pass
            new_data.append(updated)
        else:
            new_data.append(row)
    return new_data, updated_ids


@confirm_action("удаление записи")
@handle_db_errors
def delete(
    table_data: List[Dict[str, Any]],
    where_clause: Dict[str, Any],
) -> tuple[List[Dict[str, Any]], List[int]]:
    if not where_clause:
        raise ValueError("Условие where обязательно для delete")

    deleted_ids: List[int] = []
    new_data: List[Dict[str, Any]] = []
    for row in table_data:
        if not isinstance(row, dict):
            continue
        if _match_where(row, where_clause):
            if "ID" in row:
                try:
                    deleted_ids.append(int(row["ID"]))
                except Exception:
                    pass
            continue
        new_data.append(row)
    return new_data, deleted_ids


@handle_db_errors
def table_info(
    metadata: Dict[str, List[Dict[str, str]]],
    table_name: str,
    table_data: List[Dict[str, Any]],
) -> tuple[str, int]:
    schema = _schema(metadata, table_name)
    cols_display = ", ".join([f"{c['name']}:{c['type']}" for c in schema])
    return cols_display, len(table_data)
