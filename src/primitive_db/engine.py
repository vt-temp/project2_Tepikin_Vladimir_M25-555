#!/usr/bin/env python3

from __future__ import annotations

import re
import shlex
from pathlib import Path
from typing import Any, List

from . import core
from . import parser
from . import utils

try:
    from prettytable import PrettyTable
except ModuleNotFoundError:  # pragma: no cover
    PrettyTable = None  # type: ignore[assignment]


def welcome() -> None:
    print("database")
    print()
    print("***Операции с данными***")
    print()
    print("Функции:")
    print('<command> insert into <имя_таблицы> values (<значение1>, <значение2>, ...) - создать запись.')
    print('<command> select from <имя_таблицы> where <столбец> = <значение> - прочитать записи по условию.')
    print('<command> select from <имя_таблицы> - прочитать все записи.')
    print('<command> update <имя_таблицы> set <столбец1> = <новое_значение1> where <столбец_условия> = <значение_условия> - обновить запись.')
    print('<command> delete from <имя_таблицы> where <столбец> = <значение> - удалить запись.')
    print('<command> info <имя_таблицы> - вывести информацию о таблице.')
    print()
    print("Дополнительно (управление таблицами):")
    print("<command> create_table <имя_таблицы> <столбец1:тип> <столбец2:тип> .. - создать таблицу")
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
    return str(Path(__file__).resolve().parent / "db_meta.json")


def _data_file_path(table_name: str) -> Path:
    return Path(__file__).resolve().parent / "data" / f"{table_name}.json"


def _render_rows(schema: list[dict[str, str]], rows: list[dict[str, Any]]) -> None:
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

        # Загружаем метаданные в начале каждой итерации
        metadata = utils.load_metadata(meta_file)

        # --- CRUD commands ---
        try:
            if cmd == "insert":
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
                table_data, new_id = core.insert(metadata, table_name, values, table_data)
                utils.save_table_data(table_name, table_data)
                print(
                    f'Запись с ID={new_id} успешно добавлена в таблицу "{table_name}".'
                )
                continue

            if cmd == "select":
                m = re.fullmatch(
                    r"\s*select\s+from\s+([A-Za-z_][A-Za-z0-9_]*)(?:\s+where\s+(.+))?\s*",
                    user_input,
                    flags=re.IGNORECASE,
                )
                if not m:
                    raise ValueError(f"Некорректное значение: {user_input}. Попробуйте снова.")
                table_name = m.group(1)
                where_clause = (
                    parser.parse_where_clause(m.group(2)) if m.group(2) else None
                )
                table_data = utils.load_table_data(table_name)
                rows = core.select(table_data, where_clause=where_clause)
                schema = metadata.get(table_name)
                if not schema:
                    raise ValueError(f'Таблица "{table_name}" не существует.')
                _render_rows(schema, rows)
                continue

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
                table_data, updated_ids = core.update(
                    metadata,
                    table_name,
                    table_data,
                    set_clause=set_clause,
                    where_clause=where_clause,
                )
                utils.save_table_data(table_name, table_data)
                if len(updated_ids) == 1:
                    print(
                        f'Запись с ID={updated_ids[0]} в таблице "{table_name}" успешно обновлена.'
                    )
                elif len(updated_ids) > 1:
                    print(
                        f'Обновлено записей: {len(updated_ids)} в таблице "{table_name}".'
                    )
                else:
                    print("Записи для обновления не найдены.")
                continue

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
                table_data, deleted_ids = core.delete(table_data, where_clause=where_clause)
                utils.save_table_data(table_name, table_data)
                if len(deleted_ids) == 1:
                    print(
                        f'Запись с ID={deleted_ids[0]} успешно удалена из таблицы "{table_name}".'
                    )
                elif len(deleted_ids) > 1:
                    print(
                        f'Удалено записей: {len(deleted_ids)} из таблицы "{table_name}".'
                    )
                else:
                    print("Записи для удаления не найдены.")
                continue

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
                cols_display, count = core.table_info(metadata, table_name, table_data)
                print(f"Таблица: {table_name}")
                print(f"Столбцы: {cols_display}")
                print(f"Количество записей: {count}")
                continue

        except ValueError as e:
            # Для CRUD веток и парсинга
            print(e)
            continue

        # --- Table management (Specification2) ---
        try:
            args: List[str] = shlex.split(user_input)
        except ValueError:
            print(f"Некорректное значение: {user_input}. Попробуйте снова.")
            continue

        if cmd == "create_table":
            if len(args) < 2:
                print(f"Некорректное значение: {' '.join(args[1:])}. Попробуйте снова.")
                continue
            table_name = args[1]
            columns = args[2:]
            try:
                metadata = core.create_table(metadata, table_name, columns)
                utils.save_metadata(meta_file, metadata)
                # Инициализируем файл данных таблицы
                utils.save_table_data(table_name, [])
                cols_display = ", ".join([f"{c['name']}:{c['type']}" for c in metadata[table_name]])
                print(f'Таблица "{table_name}" успешно создана со столбцами: {cols_display}')
            except ValueError as e:
                print(e)
            continue

        if cmd == "drop_table":
            if len(args) != 2:
                print(f"Некорректное значение: {' '.join(args[1:])}. Попробуйте снова.")
                continue
            table_name = args[1]
            try:
                metadata = core.drop_table(metadata, table_name)
                utils.save_metadata(meta_file, metadata)
                # Удаляем файл данных таблицы, если есть
                try:
                    _data_file_path(table_name).unlink(missing_ok=True)
                except Exception:
                    pass
                print(f'Таблица "{table_name}" успешно удалена.')
            except ValueError as e:
                print(e)
            continue

        if cmd == "list_tables":
            tables = core.list_tables(metadata)
            if not tables:
                print("(нет таблиц)")
            else:
                for t in tables:
                    print(f"- {t}")
            continue

        # Неизвестная команда
        print(f"Функции {cmd} нет. Попробуйте снова.")

