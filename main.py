# Точка входа: консольный помощник по готовому индексу.
# Запуск:  python main.py
# Режим и top_k при старте: RAG_MODE=search|gemini, RAG_TOP_K=2 (см. README).
import sys

from rag.requests import console
from rag.requests.modes import MODE_TITLES, parse_mode


def run():
    try:
        mode, top_k = console.start_settings()
    except ValueError as error:
        print("Ошибка настройки:", error)
        return 1

    print(console.banner(mode, top_k))
    print("Загрузка модели и индекса...")
    try:
        # Импорт загружает embedding-модель один раз на весь запуск.
        from rag.requests import controller
        pairs = controller.load_index()
    except (FileNotFoundError, ValueError) as error:
        print("Ошибка:", error)
        return 1
    print(f"Индекс загружен: {len(pairs)} фрагментов.")

    show_prompt = False
    while True:
        try:
            line = input("\nВопрос: ")
        except (EOFError, KeyboardInterrupt):
            print("\nВыход.")
            return 0

        kind, value = console.classify(line)

        if kind == "empty":
            print(console.EMPTY_MESSAGE)
            continue
        if kind == "exit":
            print("Выход.")
            return 0

        if kind == "command":
            name, arg = value
            try:
                if name == "mode":
                    mode = parse_mode(arg)
                    print("Режим:", MODE_TITLES[mode])
                elif name == "k":
                    top_k = console.parse_top_k(arg)
                    print("top_k =", top_k)
                elif name == "prompt":
                    show_prompt = not show_prompt
                    print("Полный запрос к Gemini:", "показывать" if show_prompt else "скрыт")
                elif name == "help":
                    print(console.HELP_TEXT)
                else:
                    print(f"Неизвестная команда /{name}. Справка — /help")
            except ValueError as error:
                print("Ошибка:", error)
            continue

        try:
            result = controller.ask(value, top_k, mode, pairs)
        except ValueError as error:
            print("Ошибка:", error)
            continue
        print(console.format_result(result, show_prompt))


if __name__ == "__main__":
    sys.exit(run())
