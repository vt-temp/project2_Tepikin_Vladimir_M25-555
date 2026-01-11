#!/usr/bin/env python3

from .engine import run


def main() -> None:
    """Точка входа CLI-приложения: запускает основной цикл БД."""
    run()


if __name__ == "__main__":
    main()

