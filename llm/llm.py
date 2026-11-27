import os
import httpx2

from prompt_builder import build_prompt
from google.genai import errors
from pathlib import Path
from dotenv import load_dotenv


def get_llm_response(chunks, user_query, mode="demo"):

    if not chunks:
        return "No information in DB for answer"
    elif mode == "demo":
        return f"[DEMO without generation]\n{chunks[0]}"
    elif mode == "gemini":
        from google import genai

        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise ValueError("GEMINI API key not set")

        prompt = build_prompt(chunks, user_query)
        model_name = os.getenv("GEMINI_MODEL_NAME" , "")

        if not model_name:
            raise ValueError("GEMINI model not set")

        with genai.Client(api_key=key, http_options={"timeout": 30000}) as client:
            response = client.models.generate_content(model=model_name, contents=prompt)
            answer = (response.text or "").strip()

        if not answer:
            raise ValueError("GEMINI didn't return the answer")
        else:
            return answer

    else:
        raise ValueError("Unknown mode")


if __name__ == "__main__":
    env_path = Path(__file__).resolve().parent.parent / ".env"
    load_dotenv(env_path)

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
    for case in cases:
        chunks_for_llm.extend(case["chunks"])

    mode = "demo"

    for case in cases:
        user_query_for_llm = case["question"]

        print(f"\nПроверка: {case['name']}")
        print(f"Вопрос: {user_query_for_llm}")

        try:
            llm_answer = get_llm_response(chunks_for_llm, user_query_for_llm, mode)

            print(f"Users question: {user_query_for_llm}")
            print(f"LLM answer: {llm_answer}")
        except ValueError as e:
            print(f"Settings or result error: {e}")
        except errors.APIError as api_e:
            print(f"API Error; {api_e.code}: {api_e.message}")
        except httpx2.TimeoutException:
            print("Timeout error")
        except httpx2.RequestError as request_e:
            print(f"Couldn't make request; {request_e}")