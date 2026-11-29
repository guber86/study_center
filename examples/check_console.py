# Этап 7 / консоль: проверка ввода, команд и режимов без загрузки модели.
# Запуск:  python -m examples.check_console
from rag.requests import console
from rag.requests.modes import parse_mode, MODE_SEARCH, MODE_GEMINI

cases = [
    ("", "empty"),
    ("    ", "empty"),
    ("выход", "exit"),
    ("EXIT", "exit"),
    ("/mode генерация", "command"),
    ("/k 4", "command"),
    ("Сколько стоит курс?", "question"),
]
for line, expected in cases:
    kind, value = console.classify(line)
    assert kind == expected, (line, kind)
    print(f"{line!r:24} -> {kind} {value if value else ''}")

assert parse_mode("поиск") == MODE_SEARCH
assert parse_mode("GEMINI") == MODE_GEMINI
for bad in ("", "чат"):
    try:
        parse_mode(bad)
        raise AssertionError(bad)
    except ValueError as error:
        print("Режим", repr(bad), "->", error)

assert console.parse_top_k("4") == 4
for bad in ("0", "-1", "два"):
    try:
        console.parse_top_k(bad)
        raise AssertionError(bad)
    except ValueError as error:
        print("top_k", repr(bad), "->", error)

print("\nСообщение на пустой вопрос:", console.EMPTY_MESSAGE)
print("Все проверки консоли пройдены.")
