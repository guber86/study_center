"""Отдельный запуск проверки качества по пяти размеченным случаям."""
import argparse
import os
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx2
from dotenv import load_dotenv
from google.genai import errors

from llm.check_llm_answer import (
    ReviewCancelled,
    check_llm_answer_consistency,
    ask_yes_no,
    add_final_status_for_llm_answer,
)
from llm.llm import get_llm_response
from llm.journal import save_review_log


def run_quality_checks(mode="demo", logs_dir=None):
    """Проверить случаи с общим контекстом, запросить оценку и сохранить журнал."""

    cases = [
        {
            "name": "Переформулировка",
            "question": "Я свободен по вечерам. Когда можно учиться Пайтону?",
            "chunks": [
                "Занятия курса «Основы Пайтона» проходят по понедельникам "
                "и средам с 18:00 до 20:00.",
            ],
            "required_facts": ["занятия понедельник и среда", "18:00-20:00", "Основы Пайтона"],
            "answerable": True,
        },
        {
            "name": "Два необходимых факта",
            "question": "Как получить запись пропущенного урока и сколько ждать?",
            "chunks": [
                "При пропуске занятия студент может запросить запись "
                "у администратора.",
                "Запрошенную запись пропущенного занятия предоставляют "
                "в течение трех рабочих дней.",
            ],
            "required_facts": ["запросить у администратора", "в течение трех рабочих дней"],
            "answerable": True,
        },
        {
            "name": "Сведения о разных курсах",
            "question": "Сколько стоит месяц Джаваскрипта?",
            "chunks": [
                "Месяц обучения на курсе «Основы Пайтона» стоит 48000 драмов.",
                "Месяц обучения на курсе «Основы Джаваскрипта» стоит 52000 драмов.",
            ],
            "required_facts": ["оплата за месяц", "курс Основы Джаваскрипт", "стоимость 52000", "валюта драмы"],
            "answerable": True,
        },
        {
            "name": "Несколько условий",
            "question": "Достаточно ли выполнить проект для получения сертификата?",
            "chunks": [
                "Для получения сертификата нужно выполнить итоговый проект "
                "и посетить не меньше 75 процентов занятий.",
            ],
            "required_facts": ["выполнить итоговый проект", "посетить не < 75% занятий"],
            "answerable": True,
        },
        {
            "name": "Нехватка сведений",
            "question": "Есть ли общежитие для студентов?",
            "chunks": [
                "Учебный центр «Вектор» находится на улице Учебная, дом 12.",
                "Учебные аудитории центра «Вектор» расположены на втором этаже.",
            ],
            "required_facts": [],
            "answerable": False,
        },
    ]

    chunks_for_llm = []
    review_record = []

    started = datetime.now().astimezone()

    logs_dir = Path(logs_dir) if logs_dir is not None else Path(__file__).resolve().parent.parent / "logs"
    log_path = logs_dir / f"review_{started:%Y-%m-%d_%H-%M-%S_%f}.json"

    journal = {
        "started_at": started.isoformat(),
        "mode": mode,
        "run_type": "quality",
        "model": os.getenv("GEMINI_MODEL_NAME") if mode == "gemini" else None,
        "context_source": "Общий набор тестовых фрагментов; поиск не проверяется",
        "reviews": review_record,
    }

    for case in cases:
        chunks_for_llm.extend(case["chunks"])


    for case in cases:
        user_query_for_llm = case["question"]

        print(f"\nПроверка: {case['name']}")
        print(f"Вопрос: {user_query_for_llm}")

        review_case: dict[str, Any] = {
            "case_name": case["name"],
            "question": case["question"],
            "context": chunks_for_llm.copy(),
            "required_facts": case["required_facts"].copy(),
            "answerable": case["answerable"],
            "answer": None,
            "preliminary_check": None,
            "manual_review": None,
            "error": None,
            "review_cancelled": False,
        }

        try:
            llm_answer = get_llm_response(chunks_for_llm, user_query_for_llm, mode)
            check_result = check_llm_answer_consistency(case, llm_answer)

            review_case["answer"] = llm_answer
            review_case["preliminary_check"] = check_result
            review_case["manual_review"] = None


            print("\nПереданный контекст:")
            for index, chunk in enumerate(chunks_for_llm, start=1):
                print(f"{index}. {chunk}")

            print("\nОбязательные факты:")
            for fact in case["required_facts"]:
                print(f"- {fact}")
            if not case["required_facts"]:
                print("- Подтверждённых фактов для ответа нет.")

            print(f"\nОтвет модели:\n{llm_answer}")
            print(f"Предварительная оценка: {check_result['status']} — {check_result['reason']}")

            if check_result["needs_manual_review"]:
                not_all_facts = ask_yes_no("В ответе отсутствует хотя бы один обязательный факт?")
                unsupported_claims = ask_yes_no("Есть утверждения, не подтверждённые переданным контекстом?")

                review_case["manual_review"] = {
                    "not_full": not_all_facts,
                    "unsupported_claims": unsupported_claims,
                    "status": add_final_status_for_llm_answer(not_all_facts, unsupported_claims),
                }

        except ReviewCancelled:
            review_case["review_cancelled"] = True
        except ValueError as e:
            print(f"Ошибка настроек или результата: {e}")
            review_case["error"] = {"type": "settings", "code": None, "message": str(e)}
        except errors.APIError as api_e:
            print(f"Ошибка API {api_e.code}: {api_e.message}")
            review_case["error"] = {"type": "api_error", "code": api_e.code, "message": api_e.message}
        except httpx2.TimeoutException as e:
            print("Превышено время ожидания ответа.")
            review_case["error"] = {"type": "timeout", "code": None, "message": str(e)}
        except httpx2.RequestError as request_e:
            print(f"Сетевая ошибка: {request_e}")
            review_case["error"] = {"type": "request_error", "code": None, "message": str(request_e)}

        review_record.append(review_case)

        try:
            save_review_log(log_path, journal)
        except (OSError, TypeError, ValueError) as e:
            print(f"Не удалось сохранить журнал: {e}")
            print("Проверки остановлены. Результаты остаются в памяти.")
            break
        else:
            print(f"Журнал сохранён: {log_path}")


        if review_case["review_cancelled"]:
            print("Итог: ручная оценка не завершена.")
        elif review_case["error"]:
            print("Итог: ошибка при выполнении проверки.")
        elif review_case["manual_review"] is not None:
            print(f"Итог ручной оценки: {review_case['manual_review']['status']}")
        else:
            print(f"Итог: {check_result['status']}")

        if review_case["review_cancelled"]:
            print("Опрос завершён командой exit.")
            break

    return journal, log_path


def main():
    parser = argparse.ArgumentParser(description="Проверка качества ответов MiniRAG")
    parser.add_argument("--mode", choices=("demo", "gemini"), default="demo")
    parser.add_argument("--logs-dir", type=Path)
    args = parser.parse_args()
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    print(f"Проверка качества. Режим: {args.mode}.")
    run_quality_checks(args.mode, args.logs_dir)


if __name__ == "__main__":
    main()
