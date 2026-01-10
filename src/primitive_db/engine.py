#!/usr/bin/env python3

def welcome() -> None:
    print("project")
    print()
    print("Первая попытка запустить проект!")
    print()
    print("***")
    print("<command> exit - выйти из программы")
    print("<command> help - справочная информация")

    while True:
        try:
            cmd = input("Введите команду: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            print("Выход из программы.")
            break

        if not cmd:
            continue

        if cmd == "exit":
            print("Выход из программы.")
            break
        elif cmd == "help":
            print()
            print("<command> exit - выйти из программы")
            print("<command> help - справочная информация")
            print()
            continue
        else:
            print(f"Неизвестная команда: {cmd}")
