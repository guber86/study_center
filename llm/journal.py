"""Сохранение JSON-журналов обычных запросов и проверок качества."""
import json


def save_review_log(log_path, journal):
    log_path.parent.mkdir(parents=True, exist_ok=True)

    content = json.dumps(journal, ensure_ascii=False, indent=2)

    temporary_path = log_path.with_suffix(".tmp")
    temporary_path.write_text(content, encoding="utf-8")
    temporary_path.replace(log_path)
