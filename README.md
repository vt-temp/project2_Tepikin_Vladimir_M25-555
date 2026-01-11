# Project2 — Primitive DB

## Управление таблицами

Доступные команды:

- `create_table <имя_таблицы> <столбец1:тип> <столбец2:тип> ...` — создать таблицу.
- `list_tables` — показать список всех таблиц.
- `drop_table <имя_таблицы>` — удалить таблицу.
- `help` — показать справочную информацию.
- `exit` — выйти.

Поддерживаемые типы: `int`, `str`, `bool`.

Пример сессии:

```bash
>>> database

Введите команду: create_table users name:str age:int is_active:bool
Таблица "users" успешно создана со столбцами: ID:int, name:str, age:int, is_active:bool

Введите команду: list_tables
- users

Введите команду: drop_table users
Таблица "users" успешно удалена.
```

Метаданные таблиц сохраняются в `src/primitive_db/data/db_meta.json`.

## CRUD-операции

Данные каждой таблицы хранятся в отдельном JSON-файле в директории `src/primitive_db/data/`.
Например, для таблицы `users` будет файл `src/primitive_db/data/users.json`.

Доступные команды:

- `insert into <имя_таблицы> values (<значение1>, <значение2>, ...)` — создать запись (значение `ID` не передаётся).
- `select from <имя_таблицы>` — вывести все записи таблицы.
- `select from <имя_таблицы> where <столбец> = <значение>` — вывести записи по условию.
- `update <имя_таблицы> set <столбец> = <значение>[, ...] where <столбец> = <значение>` — обновить записи по условию.
- `delete from <имя_таблицы> where <столбец> = <значение>` — удалить записи по условию.
- `info <имя_таблицы>` — показать схему и количество записей.

Подсказки по синтаксису значений:

- Строки — только в двойных кавычках: `"Sergei"`
- Bool — `true` / `false`
- Int — целые числа

Пример сессии:

```bash
>>> database

>>> Введите команду: create_table users name:str age:int is_active:bool
Таблица "users" успешно создана со столбцами: ID:int, name:str, age:int, is_active:bool

>>> Введите команду: insert into users values ("Sergei", 28, true)
Запись с ID=1 успешно добавлена в таблицу "users".

>>> Введите команду: select from users where age = 28
+----+--------+-----+-----------+
| ID |  name  | age | is_active |
+----+--------+-----+-----------+
| 1  | Sergei | 28  |   True    |
+----+--------+-----+-----------+

>>> Введите команду: update users set age = 29 where name = "Sergei"
Запись с ID=1 в таблице "users" успешно обновлена.

>>> Введите команду: delete from users where ID = 1
Запись с ID=1 успешно удалена из таблицы "users".

>>> Введите команду: info users
Таблица: users
Столбцы: ID:int, name:str, age:int, is_active:bool
Количество записей: 0
```

## Декораторы (Specification4)

Добавлены декораторы (см. `src/decorators.py`):

- Централизованная обработка ошибок (`ValueError`, `KeyError`, `FileNotFoundError`).
- Подтверждение опасных операций: `drop_table` и `delete`.
- Замер времени выполнения: операции `insert` и `select` печатают длительность.
- Кэширование `select`: повторяющиеся запросы к неизменённым данным берутся из кэша; кэш сбрасывается после операций записи.

Пример подтверждения удаления:

```bash
>>> Введите команду: drop_table users
Вы уверены, что хотите выполнить "удаление таблицы"? [y/n]: n
Операция отменена.
```

## Asciinema

TODO: добавьте запись asciinema и вставьте ссылку сюда.

Идея для финальной демонстрации:

1. `poetry install`, затем `poetry run database`.
2. `create_table users name:str age:int is_active:bool`.
3. `insert ...`, затем `select ...` (видно сообщение со временем выполнения).
4. `delete from users where ID = 1` и `drop_table users` (видно подтверждение `[y/n]`).
