from __future__ import annotations

import time
from collections.abc import Callable
from functools import wraps
from typing import Any, TypeVar

T = TypeVar("T")


def handle_db_errors(func: Callable[..., T]) -> Callable[..., T | None]:
    """Декоратор для централизованной обработки ошибок в БД.

    Перехватывает (минимум): KeyError, ValueError, FileNotFoundError.
    Печатает понятное сообщение и возвращает None.
    """

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> T | None:
        try:
            return func(*args, **kwargs)
        except FileNotFoundError:
            print(
                "Ошибка: Файл данных не найден. Возможно, база данных не "
                "инициализирована."
            )
        except KeyError as e:
            print(f"Ошибка: Таблица или столбец {e} не найден.")
        except ValueError as e:
            print(f"Ошибка валидации: {e}")
        except Exception as e:  # pragma: no cover
            print(f"Произошла непредвиденная ошибка: {e}")
        return None

    return wrapper


def confirm_action(
    action_name: str,
) -> Callable[[Callable[..., T]], Callable[..., T | None]]:
    """Фабрика декораторов, запрашивающая подтверждение опасной операции."""

    def decorator(func: Callable[..., T]) -> Callable[..., T | None]:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T | None:
            answer = input(
                f'Вы уверены, что хотите выполнить "{action_name}"? [y/n]: '
            ).strip().lower()
            if answer != "y":
                print("Операция отменена.")
                return None
            return func(*args, **kwargs)

        return wrapper

    return decorator


def log_time(func: Callable[..., T]) -> Callable[..., T]:
    """Замеряет время выполнения функции и печатает его."""

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> T:
        start = time.monotonic()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed = time.monotonic() - start
            print(f"Функция {func.__name__} выполнилась за {elapsed:.3f} секунд.")

    return wrapper


def create_cacher() -> Callable[[Any, Callable[[], T]], T]:
    """Создаёт простой кэш на основе замыкания.

    Возвращает функцию cache_result(key, value_func):
    - если key есть в кэше — возвращает кэшированное значение;
    - иначе вызывает value_func(), сохраняет результат в кэш и возвращает его.

    У возвращаемой функции также есть метод .clear() для очистки кэша.
    """

    cache: dict[Any, Any] = {}

    def cache_result(key: Any, value_func: Callable[[], T]) -> T:
        if key in cache:
            return cache[key]
        value = value_func()
        cache[key] = value
        return value

    def clear() -> None:
        cache.clear()

    cache_result.clear = clear  # type: ignore[attr-defined]
    return cache_result
