from __future__ import annotations

import time
from collections.abc import Callable
from functools import wraps
from typing import Any, ParamSpec, TypeVar

T = TypeVar("T")
P = ParamSpec("P")


def handle_db_errors(func: Callable[..., T]) -> Callable[..., T | None]:
    """Декоратор для централизованной обработки ошибок в БД.

    Перехватывает (минимум): KeyError, ValueError, FileNotFoundError.
    Печатает понятное сообщение и возвращает None.
    """

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> T | None:
        """Внутренняя обёртка: перехватывает ошибки и печатает сообщение."""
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
        """Декоратор, добавляющий запрос подтверждения перед вызовом func."""
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T | None:
            """Внутренняя обёртка: спрашивает подтверждение и вызывает func."""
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
        """Внутренняя обёртка: замеряет время выполнения и печатает результат."""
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
        """Вернуть значение по ключу из кэша или вычислить его через value_func."""
        if key in cache:
            return cache[key]
        value = value_func()
        cache[key] = value
        return value

    def clear() -> None:
        """Очистить внутренний словарь кэша."""
        cache.clear()

    cache_result.clear = clear  # type: ignore[attr-defined]
    return cache_result


def return_default_on(
    *exceptions: type[BaseException],
    default_factory: Callable[[], T],
) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Фабрика декораторов: при исключении вернуть значение по умолчанию.

    Полезно для устранения повторяющихся блоков вида:
    try: ... except FileNotFoundError: return <default>
    """

    if not exceptions:
        raise ValueError("Не указаны исключения для return_default_on")

    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        """Декоратор, возвращающий значение по умолчанию при указанных исключениях."""
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            """Внутренняя обёртка: ловит исключения и возвращает default_factory()."""
            try:
                return func(*args, **kwargs)
            except exceptions:
                return default_factory()

        return wrapper

    return decorator
