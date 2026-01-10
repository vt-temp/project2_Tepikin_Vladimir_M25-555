#!/usr/bin/env python3

from pathlib import Path
import shlex
from typing import List

from . import core
from . import utils


def welcome() -> None:
    print("project")
    print()
    print("Первая попытка запустить проект!")
    print()
    print("***")
    print("<command> exit - выйти из программы")
    print("<command> help - справочная информация")


def print_help() -> None:
    """Печатает справочное сообщение для режима управления таблицами."""

    print("\n***Процесс работы с таблицей***")
    print("Функции:")
    print("<command> create_table <имя_таблицы> <столбец1:тип> .. - создать таблицу")
    print("<command> list_tables - показать список всех таблиц")
    print("<command> drop_table <имя_таблицы> - удалить таблицу")

    print("\nОбщие команды:")
    print("<command> exit - выход из программы")
    print("<command> help - справочная информация\n")


def _meta_path() -> str:
    return str(Path(__file__).resolve().parent / "db_meta.json")


def run() -> None:
    """Главный цикл работы менеджера таблиц в базе данных."""
    welcome()
    meta_file = _meta_path()

    while True:
        try:
            user_input = input("Введите команду: ")
        except (EOFError, KeyboardInterrupt):
            print()
            print("Выход из программы.")
            break

        if not user_input or not user_input.strip():
            continue

        try:
            args: List[str] = shlex.split(user_input)
        except ValueError:
            print(f"Некорректное значение: {user_input}. Попробуйте снова.")
            continue

        cmd = args[0]

        if cmd == "exit":
            print("Выход из программы.")
            break
        if cmd == "help":
            print_help()
            continue

        # Загружаем метаданные в начале каждой итерации
        metadata = utils.load_metadata(meta_file)

        if cmd == "create_table":
            if len(args) < 2:
                print(f"Некорректное значение: {' '.join(args[1:])}. Попробуйте снова.")
                continue
            table_name = args[1]
            columns = args[2:]
            try:
                metadata = core.create_table(metadata, table_name, columns)
                utils.save_metadata(meta_file, metadata)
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

