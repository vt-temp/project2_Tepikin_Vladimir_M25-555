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

Метаданные таблиц сохраняются в `src/primitive_db/db_meta.json`.
