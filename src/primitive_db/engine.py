#!/usr/bin/env python3

from __future__ import annotations

import re
import shlex
from pathlib import Path
from typing import Any, List

from ..decorators import create_cacher, handle_db_errors, log_time, return_default_on
from . import core, parser, utils
from .constants import DB_META_PATH, table_data_path

# prettytable — необязательная зависимость для красивого вывода таблиц.
try:
    from prettytable import PrettyTable
except ModuleNotFoundError:  # pragma: no cover
    PrettyTable = None  # type: ignore[assignment]


_select_cache = create_cacher()


def welcome() -> None:
    """Печатает приветствие и краткую справку по доступным командам."""
    print("database")
    print()
    print("***Операции с данными***")
    print()
    print("Функции:")
    print(
        "<command> insert into <имя_таблицы> values (<значение1>, <значение2>, ...) "
        "- создать запись."
    )
    print(
        "<command> select from <имя_таблицы> where <столбец> = <значение> "
        "- прочитать записи по условию."
    )
    print("<command> select from <имя_таблицы> - прочитать все записи.")
    print(
        "<command> update <имя_таблицы> set <столбец1> = <новое_значение1> "
        "where <столбец_условия> = <значение_условия> - обновить запись."
    )
    print(
        "<command> delete from <имя_таблицы> where <столбец> = <значение> "
        "- удалить запись."
    )
    print('<command> info <имя_таблицы> - вывести информацию о таблице.')
    print()
    print("Дополнительно (управление таблицами):")
    print(
        "<command> create_table <имя_таблицы> <столбец1:тип> <столбец2:тип> .. "
        "- создать таблицу"
    )
    print("<command> list_tables - показать список всех таблиц")
    print("<command> drop_table <имя_таблицы> - удалить таблицу")
    print()
    print("Общие команды:")
    print("<command> exit - выход из программы")
    print("<command> help - справочная информация")


def print_help() -> None:
    """Печатает справочное сообщение (таблицы + CRUD)."""

    welcome()
    print()


def _meta_path() -> str:
    """Вернуть путь к файлу метаданных БД (db_meta.json) в виде строки."""
    return str(DB_META_PATH)


def _data_file_path(table_name: str) -> Path:
    """Вернуть путь к файлу данных таблицы по имени таблицы."""
    return table_data_path(table_name)


def _missing_mtime() -> int | None:
    """Значение mtime по умолчанию, если файл отсутствует."""
    return None


@return_default_on(FileNotFoundError, default_factory=_missing_mtime)
def _safe_mtime_ns(path: Path) -> int | None:
    """Вернуть mtime файла в наносекундах или None, если файла нет."""
    return path.stat().st_mtime_ns


def _render_rows(schema: list[dict[str, str]], rows: list[dict[str, Any]]) -> None:
    """Отобразить строки в виде таблицы (prettytable).

    Используется для вывода результата select.
    """
    if PrettyTable is None:
        raise ValueError(
            "Библиотека prettytable не установлена. Установите зависимость и повторите."
        )

    columns = [c["name"] for c in schema]
    table = PrettyTable()
    table.field_names = columns

    for row in rows:
        table.add_row([row.get(col, "") for col in columns])

    print(table)


def _where_key(
    where_clause: dict[str, Any] | None,
) -> tuple[tuple[str, Any], ...] | None:
    """Преобразовать where_clause в хэшируемый ключ для кэша select."""
    if not where_clause:
        return None
    return tuple(sorted(where_clause.items(), key=lambda kv: kv[0]))


def _invalidate_select_cache() -> None:
    """Сбросить кэш результатов select (например, после insert/update/delete)."""
    _select_cache.clear()  # type: ignore[attr-defined]


def _compute_select(
    *,
    table_name: str,
    metadata: dict,
    where_clause: dict[str, Any] | None,
) -> tuple[list[dict[str, str]], list[dict[str, Any]]]:
    """Вычислить (schema, rows) для select без использования кэша."""
    table_data = utils.load_table_data(table_name)
    rows = core.select(table_data, where_clause=where_clause)
    if rows is None:
        raise ValueError("Не удалось выполнить select")
    schema = metadata.get(table_name)
    if not schema:
        raise ValueError(f'Таблица "{table_name}" не существует.')
    return schema, rows


@log_time
def insert(*, user_input: str, metadata: dict) -> None:
    """Разобрать команду insert и записать новую строку в файл данных таблицы."""
    m = re.fullmatch(
        r"\s*insert\s+into\s+([A-Za-z_][A-Za-z0-9_]*)\s+values\s*\((.*)\)\s*",
        user_input,
        flags=re.IGNORECASE,
    )
    if not m:
        raise ValueError(f"Некорректное значение: {user_input}. Попробуйте снова.")
    table_name = m.group(1)
    values = parser.parse_values_list(m.group(2))
    table_data = utils.load_table_data(table_name)
    result = core.insert(metadata, table_name, values, table_data)
    if result is None:
        return
    table_data, new_id = result
    utils.save_table_data(table_name, table_data)
    _invalidate_select_cache()
    print(f'Запись с ID={new_id} успешно добавлена в таблицу "{table_name}".')


@log_time
def select(*, user_input: str, metadata: dict, meta_file: str) -> None:
    """Разобрать команду select и вывести строки, используя кэш при возможности."""
    m = re.fullmatch(
        r"\s*select\s+from\s+([A-Za-z_][A-Za-z0-9_]*)(?:\s+where\s+(.+))?\s*",
        user_input,
        flags=re.IGNORECASE,
    )
    if not m:
        raise ValueError(f"Некорректное значение: {user_input}. Попробуйте снова.")
    table_name = m.group(1)
    where_clause = parser.parse_where_clause(m.group(2)) if m.group(2) else None

    data_mtime = _safe_mtime_ns(_data_file_path(table_name))
    meta_mtime = _safe_mtime_ns(Path(meta_file))
    cache_key = (
        "select",
        table_name,
        _where_key(where_clause),
        data_mtime,
        meta_mtime,
    )
    schema, rows = _select_cache(
        cache_key,
        lambda: _compute_select(
            table_name=table_name,
            metadata=metadata,
            where_clause=where_clause,
        ),
    )
    _render_rows(schema, rows)


@handle_db_errors
def _process_command(user_input: str, metadata: dict, meta_file: str) -> None:
    """Обработать одну пользовательскую команду и выполнить соответствующую операцию."""
    cmd = user_input.strip().split(maxsplit=1)[0]

    if cmd == "insert":
        insert(user_input=user_input, metadata=metadata)
        return

    if cmd == "select":
        select(user_input=user_input, metadata=metadata, meta_file=meta_file)
        return

    if cmd == "update":
        m = re.fullmatch(
            r"\s*update\s+([A-Za-z_][A-Za-z0-9_]*)\s+set\s+(.+?)\s+where\s+(.+)\s*",
            user_input,
            flags=re.IGNORECASE,
        )
        if not m:
            raise ValueError(f"Некорректное значение: {user_input}. Попробуйте снова.")
        table_name = m.group(1)
        set_clause = parser.parse_set_clause(m.group(2))
        where_clause = parser.parse_where_clause(m.group(3))
        table_data = utils.load_table_data(table_name)
        result = core.update(
            metadata,
            table_name,
            table_data,
            set_clause=set_clause,
            where_clause=where_clause,
        )
        if result is None:
            return
        table_data, updated_ids = result
        utils.save_table_data(table_name, table_data)
        _invalidate_select_cache()
        if len(updated_ids) == 1:
            msg = (
                f'Запись с ID={updated_ids[0]} в таблице "{table_name}" '
                "успешно обновлена."
            )
            print(msg)
        elif len(updated_ids) > 1:
            print(f'Обновлено записей: {len(updated_ids)} в таблице "{table_name}".')
        else:
            print("Записи для обновления не найдены.")
        return

    if cmd == "delete":
        m = re.fullmatch(
            r"\s*delete\s+from\s+([A-Za-z_][A-Za-z0-9_]*)\s+where\s+(.+)\s*",
            user_input,
            flags=re.IGNORECASE,
        )
        if not m:
            raise ValueError(f"Некорректное значение: {user_input}. Попробуйте снова.")
        table_name = m.group(1)
        where_clause = parser.parse_where_clause(m.group(2))
        table_data = utils.load_table_data(table_name)
        result = core.delete(table_data, where_clause=where_clause)
        if result is None:
            return
        table_data, deleted_ids = result
        utils.save_table_data(table_name, table_data)
        _invalidate_select_cache()
        if len(deleted_ids) == 1:
            msg = (
                f"Запись с ID={deleted_ids[0]} успешно удалена из таблицы "
                f'"{table_name}".'
            )
            print(msg)
        elif len(deleted_ids) > 1:
            print(f'Удалено записей: {len(deleted_ids)} из таблицы "{table_name}".')
        else:
            print("Записи для удаления не найдены.")
        return

    if cmd == "info":
        m = re.fullmatch(
            r"\s*info\s+([A-Za-z_][A-Za-z0-9_]*)\s*",
            user_input,
            flags=re.IGNORECASE,
        )
        if not m:
            raise ValueError(f"Некорректное значение: {user_input}. Попробуйте снова.")
        table_name = m.group(1)
        table_data = utils.load_table_data(table_name)
        result = core.table_info(metadata, table_name, table_data)
        if result is None:
            return
        cols_display, count = result
        print(f"Таблица: {table_name}")
        print(f"Столбцы: {cols_display}")
        print(f"Количество записей: {count}")
        return

    # --- Управление таблицами ---
    args: List[str] = shlex.split(user_input)

    if cmd == "create_table":
        if len(args) < 2:
            value = " ".join(args[1:])
            raise ValueError(f"Некорректное значение: {value}. Попробуйте снова.")
        table_name = args[1]
        columns = args[2:]
        new_metadata = core.create_table(metadata, table_name, columns)
        if new_metadata is None:
            return
        utils.save_metadata(meta_file, new_metadata)
        utils.save_table_data(table_name, [])
        _invalidate_select_cache()
        cols_display = ", ".join(
            [f"{c['name']}:{c['type']}" for c in new_metadata[table_name]]
        )
        print(f'Таблица "{table_name}" успешно создана со столбцами: {cols_display}')
        return

    if cmd == "drop_table":
        if len(args) != 2:
            value = " ".join(args[1:])
            raise ValueError(f"Некорректное значение: {value}. Попробуйте снова.")
        table_name = args[1]
        new_metadata = core.drop_table(metadata, table_name)
        if new_metadata is None:
            return
        utils.save_metadata(meta_file, new_metadata)
        _data_file_path(table_name).unlink(missing_ok=True)
        _invalidate_select_cache()
        print(f'Таблица "{table_name}" успешно удалена.')
        return

    if cmd == "list_tables":
        tables = core.list_tables(metadata)
        if not tables:
            print("(нет таблиц)")
        else:
            for t in tables:
                print(f"- {t}")
        return

    print(f"Функции {cmd} нет. Попробуйте снова.")


def run() -> None:
    """Главный цикл работы базы данных."""
    welcome()
    meta_file = _meta_path()

    while True:
        try:
            user_input = input(">>> Введите команду: ")
        except (EOFError, KeyboardInterrupt):
            print()
            print("Выход из программы.")
            break

        if not user_input or not user_input.strip():
            continue

        cmd = user_input.strip().split(maxsplit=1)[0]

        if cmd == "exit":
            print("Выход из программы.")
            break
        if cmd == "help":
            print_help()
            continue

        metadata = utils.load_metadata(meta_file)
        _process_command(user_input, metadata, meta_file)

