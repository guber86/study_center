# Консоль: проверка ввода, команды и вывод результата.
# Модель здесь не загружается, поэтому функции можно проверить без нее.
import os

from rag.requests.modes import MODE_SEARCH, MODE_GEMINI, MODE_TITLES, parse_mode

DEFAULT_TOP_K = 2
EXIT_WORDS = {"выход", "exit", "quit", "/exit", "/q"}

EMPTY_MESSAGE = (
    "Пустой вопрос: введите текст вопроса. "
    "Справка — /help, завершение — выход."
)

HELP_TEXT = """Команды:
  /mode поиск      — режим поиска: только найденные фрагменты, Gemini не вызывается
  /mode генерация  — режим генерации: поиск + ответ модели Gemini
  /k N             — сколько фрагментов искать (top_k), например /k 4
  /prompt          — показать/скрыть полный текст запроса к Gemini
  /help            — эта справка
  выход            — завершить работу (также exit или Ctrl+C)"""


def parse_top_k(value):
    try:
        top_k = int(str(value).strip())
    except ValueError:
        raise ValueError(f"top_k должен быть целым числом, получено: «{value}».")
    if top_k <= 0:
        raise ValueError("top_k должен быть больше 0.")
    return top_k


def start_settings():
    # Режим и top_k при запуске: переменные окружения RAG_MODE и RAG_TOP_K.
    mode = parse_mode(os.getenv("RAG_MODE", MODE_SEARCH))
    top_k = parse_top_k(os.getenv("RAG_TOP_K", str(DEFAULT_TOP_K)))
    return mode, top_k


def classify(line):
    # Определяет, что ввел пользователь: пустую строку, выход, команду или вопрос.
    text = (line or "").strip()
    if not text:
        return "empty", None
    if text.lower() in EXIT_WORDS:
        return "exit", None
    if text.startswith("/"):
        parts = text[1:].split(maxsplit=1)
        name = parts[0].lower() if parts else ""
        arg = parts[1] if len(parts) > 1 else ""
        return "command", (name, arg)
    return "question", text


def banner(mode, top_k):
    return (
        "MiniRAG — помощник учебного центра «Вектор»\n"
        f"Режим: {MODE_TITLES[mode]} | top_k = {top_k}\n"
        "Задайте вопрос. Справка — /help, завершение — выход."
    )


def format_chunks(chunks):
    lines = [f"Найденные фрагменты ({len(chunks)}), по убыванию сходства:"]
    for number, (text, score) in enumerate(chunks, start=1):
        lines.append(f"  {number}. [{score:.3f}] {text}")
    return "\n".join(lines)


def format_result(result, show_prompt=False):
    lines = []
    if result["mode"] == MODE_GEMINI:
        lines.append(
            f"Режим: генерация — запрос к Gemini (модель {result['model']}) | top_k = {result['top_k']}"
        )
    else:
        lines.append(f"Режим: поиск — Gemini не вызывался | top_k = {result['top_k']}")

    lines.append(format_chunks(result["chunks"]))

    if result["mode"] == MODE_SEARCH:
        lines.append("Это результат поиска, а не ответ: проверьте, есть ли в фрагментах все нужные факты.")
        return "\n".join(lines)

    lines.append("")
    lines.append("Контекст, переданный модели:")
    lines.append(result["context"])
    if show_prompt:
        lines.append("")
        lines.append("Полный запрос к Gemini:")
        lines.append(result["prompt"])
    lines.append("")
    if result["error"]:
        lines.append(f"Ответ модели не получен: {result['error']}")
        lines.append("Найденные фрагменты показаны выше. Для работы без Gemini: /mode поиск")
    else:
        lines.append("Ответ модели Gemini:")
        lines.append(result["answer"])
    return "\n".join(lines)
