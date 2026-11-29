# Два режима работы программы (этап 5, задача 1).
# search — только поиск по индексу, Gemini не вызывается;
# gemini — поиск + ответ модели Gemini по найденному контексту.

MODE_SEARCH = "search"
MODE_GEMINI = "gemini"
MODES = (MODE_SEARCH, MODE_GEMINI)

MODE_TITLES = {
    MODE_SEARCH: "поиск (Gemini не вызывается)",
    MODE_GEMINI: "генерация (поиск + ответ модели Gemini)",
}

# Как режим можно указать в RAG_MODE или командой /mode.
MODE_ALIASES = {
    "search": MODE_SEARCH,
    "поиск": MODE_SEARCH,
    "1": MODE_SEARCH,
    "gemini": MODE_GEMINI,
    "генерация": MODE_GEMINI,
    "2": MODE_GEMINI,
}


def parse_mode(value):
    key = (value or "").strip().lower()
    if key not in MODE_ALIASES:
        raise ValueError(
            f"Неизвестный режим: «{value}». Используйте: поиск (search) или генерация (gemini)."
        )
    return MODE_ALIASES[key]
