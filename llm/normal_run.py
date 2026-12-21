"""Консольный запуск обычного запроса и запись его результата."""
import argparse
import json
import os
from datetime import datetime
from pathlib import Path

import httpx2
from dotenv import load_dotenv
from google.genai import errors

from llm.journal import save_review_log
from llm.llm import get_llm_response


def run_question(chunks, user_query, mode="gemini", logs_dir=None):
    """Вернуть (результат, путь журнала). Фрагменты подготавливает модуль поиска."""
    if mode not in ("demo", "gemini"):
        raise ValueError("Unknown mode")
    if not isinstance(user_query, str) or not user_query.strip():
        raise ValueError("Вопрос должен быть непустой строкой")
    if not isinstance(chunks, list) or not all(
        isinstance(chunk, str) and chunk.strip() for chunk in chunks
    ):
        raise ValueError("Контекст должен быть списком непустых строк")

    started = datetime.now().astimezone()
    logs_dir = Path(logs_dir) if logs_dir is not None else Path(__file__).resolve().parent.parent / "logs"
    log_path = logs_dir / f"request_{started:%Y-%m-%d_%H-%M-%S_%f}.json"
    record = {
        "question": user_query.strip(),
        "context": chunks.copy(),
        "answer": None,
        "error": None,
        "generation_status": "pending",
    }
    try:
        record["answer"] = get_llm_response(chunks, record["question"], mode)
        record["generation_status"] = "completed" if chunks else "no_context"
    except ValueError as e:
        record["error"] = {"type": "validation_error", "code": None, "message": str(e)}
    except errors.APIError as e:
        record["error"] = {"type": "api_error", "code": e.code, "message": e.message}
    except httpx2.TimeoutException as e:
        record["error"] = {"type": "timeout", "code": None, "message": str(e)}
    except httpx2.RequestError as e:
        record["error"] = {"type": "request_error", "code": None, "message": str(e)}

    if record["error"] is not None:
        record["generation_status"] = "error"
    journal = {
        "started_at": started.isoformat(),
        "run_type": "normal",
        "mode": mode,
        "model": os.getenv("GEMINI_MODEL_NAME") if mode == "gemini" else None,
        "requests": [record],
    }
    save_review_log(log_path, journal)
    return record, log_path


def main():
    parser = argparse.ArgumentParser(description="Ответ по вопросу и найденным фрагментам")
    parser.add_argument("--context-file", type=Path, required=True,
                        help="JSON со списком строк — результатами поиска")
    parser.add_argument("--question", required=True, help="Вопрос пользователя")
    parser.add_argument("--mode", choices=("demo", "gemini"), default="demo")
    parser.add_argument("--logs-dir", type=Path)
    args = parser.parse_args()
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")

    try:
        chunks = json.loads(args.context_file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"Не удалось прочитать контекст: {e}")
        return 1

    print(f"Режим: {args.mode}. " + ("Вызывается Gemini." if args.mode == "gemini" else "Без генерации Gemini."))
    print(f"Вопрос: {args.question}")
    try:
        result, log_path = run_question(chunks, args.question, args.mode, args.logs_dir)
    except (ValueError, OSError, TypeError) as e:
        print(f"Не удалось выполнить запрос или сохранить журнал: {e}")
        return 1
    if result["error"]:
        print(f"Ошибка: {result['error']['message']}")
    else:
        print(f"Ответ:\n{result['answer']}")
    print(f"Журнал сохранён: {log_path}")
    return 1 if result["error"] else 0

if __name__ == "__main__":
    raise SystemExit(main())
