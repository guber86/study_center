import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx2
from google.genai import errors

from llm.normal_run import run_question
from llm.quality_review import run_quality_checks


class TestNormalWorkflow(unittest.TestCase):
    def test_normal_request_has_no_quality_fields_or_manual_input(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("llm.normal_run.get_llm_response", return_value="Ответ") as generate:
                with patch("builtins.input", side_effect=AssertionError("Не нужен ручной ввод")):
                    result, path = run_question(["Факт"], "Вопрос", "gemini", directory)

            generate.assert_called_once_with(["Факт"], "Вопрос", "gemini")
            self.assertEqual(result["answer"], "Ответ")
            self.assertEqual(result["generation_status"], "completed")
            journal = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(journal["run_type"], "normal")
            self.assertEqual(journal["requests"], [result])
            for field in ("required_facts", "answerable", "manual_review", "preliminary_check"):
                self.assertNotIn(field, result)
            self.assertFalse(path.with_suffix(".tmp").exists())

    def test_request_errors_are_saved(self):
        failures = [
            (errors.ServerError(503, {"error": {"message": "Test service error"}}), "api_error", 503),
            (httpx2.ReadTimeout("Test timeout"), "timeout", None),
            (httpx2.ConnectError("Test connection error"), "request_error", None),
            (ValueError("Test settings error"), "validation_error", None),
        ]
        for failure, kind, code in failures:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as directory:
                with patch("llm.normal_run.get_llm_response", side_effect=failure):
                    result, path = run_question(["Факт"], "Вопрос", "gemini", directory)
                self.assertEqual(result["generation_status"], "error")
                self.assertIsNone(result["answer"])
                self.assertEqual(result["error"]["type"], kind)
                self.assertEqual(result["error"]["code"], code)
                self.assertEqual(json.loads(path.read_text())["requests"], [result])

    def test_demo_and_empty_context_do_not_create_api_client(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("google.genai.Client") as client:
                demo, _ = run_question(["Полный текст"], "Вопрос", "demo", directory)
                empty, _ = run_question([], "Вопрос", "gemini", directory)
            client.assert_not_called()
            self.assertIn("Полный текст", demo["answer"])
            self.assertEqual(empty["generation_status"], "no_context")

    def test_invalid_input_does_not_call_generation(self):
        for question, chunks in [("", ["Факт"]), ("Вопрос", "Факт"), ("Вопрос", [1]), ("Вопрос", [" "])]:
            with self.subTest(question=question, chunks=chunks):
                with patch("llm.normal_run.get_llm_response") as generate:
                    with self.assertRaises(ValueError):
                        run_question(chunks, question)
                    generate.assert_not_called()

    def test_second_run_preserves_first_journal(self):
        with tempfile.TemporaryDirectory() as directory:
            _, first = run_question(["Первый факт"], "Первый вопрос", "demo", directory)
            first_content = first.read_text()
            _, second = run_question(["Второй факт"], "Второй вопрос", "demo", directory)
            self.assertNotEqual(first, second)
            self.assertEqual(first.read_text(), first_content)
            self.assertEqual(len(list(Path(directory).glob("request_*.json"))), 2)


class TestQualityWorkflow(unittest.TestCase):
    def run_silently(self, directory):
        with contextlib.redirect_stdout(io.StringIO()):
            return run_quality_checks("demo", directory)

    def test_all_cases_are_saved_after_each_question(self):
        with tempfile.TemporaryDirectory() as directory:
            counts = []
            from llm.journal import save_review_log

            def save_and_count(path, journal):
                save_review_log(path, journal)
                counts.append(len(json.loads(path.read_text())["reviews"]))

            with patch("llm.quality_review.save_review_log", side_effect=save_and_count):
                with patch("llm.quality_review.ask_yes_no", return_value=False) as ask:
                    with patch("google.genai.Client") as client:
                        journal, path = self.run_silently(directory)

            client.assert_not_called()
            self.assertEqual(counts, [1, 2, 3, 4, 5])
            self.assertEqual(ask.call_count, 10)
            self.assertEqual(journal["run_type"], "quality")
            self.assertEqual(journal["mode"], "demo")
            self.assertEqual(json.loads(path.read_text()), journal)
            self.assertTrue(all(r["manual_review"]["status"] == "passed" for r in journal["reviews"]))
            self.assertTrue(all("required_facts" in r and "answerable" in r for r in journal["reviews"]))

    def test_exit_at_either_prompt_saves_unfinished_review(self):
        for inputs in ([" EXIT "], ["no", "exit"]):
            with self.subTest(inputs=inputs), tempfile.TemporaryDirectory() as directory:
                with patch("builtins.input", side_effect=inputs):
                    journal, path = self.run_silently(directory)
                self.assertEqual(len(journal["reviews"]), 1)
                record = json.loads(path.read_text())["reviews"][0]
                self.assertTrue(record["review_cancelled"])
                self.assertIsNone(record["manual_review"])
                self.assertIsNotNone(record["answer"])

    def test_quality_keeps_processing_after_api_failure(self):
        answers = [errors.ServerError(503, {"error": {"message": "Test failure"}})] + ["Ответ"] * 4
        with tempfile.TemporaryDirectory() as directory:
            with patch("llm.quality_review.get_llm_response", side_effect=answers):
                with patch("llm.quality_review.ask_yes_no", return_value=False):
                    journal, path = self.run_silently(directory)
            records = json.loads(path.read_text())["reviews"]
            self.assertEqual(len(records), 5)
            self.assertEqual(records[0]["error"]["code"], 503)
            self.assertIsNone(records[0]["answer"])
            self.assertIsNone(records[0]["manual_review"])
            self.assertTrue(all(r["answer"] == "Ответ" for r in records[1:]))

    def test_expected_refusal_skips_manual_review(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("llm.quality_review.get_llm_response", return_value="В базе нет ответа."):
                with patch("llm.quality_review.ask_yes_no", return_value=True) as ask:
                    journal, _ = self.run_silently(directory)
            self.assertEqual(ask.call_count, 8)
            last = journal["reviews"][-1]
            self.assertEqual(last["preliminary_check"]["status"], "passed")
            self.assertIsNone(last["manual_review"])


if __name__ == "__main__":
    unittest.main()
