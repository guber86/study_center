import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import httpx2

from llm.llm import get_llm_response


class TestLLM(unittest.TestCase):
    def test_missing_key_does_not_create_client(self):
        # Изолируем тест от реальных переменных окружения и ключей.
        with patch.dict(os.environ, {}, clear=True):
            with patch("google.genai.Client") as client_class:
                with self.assertRaisesRegex(ValueError, "API key"):
                    get_llm_response(["Fact"], "Question", mode="gemini")

                client_class.assert_not_called()

    def test_returns_model_answer(self):
        settings = {
            "GEMINI_API_KEY": "test-key",
            "GEMINI_MODEL_NAME": "test-model",
        }

        with patch.dict(os.environ, settings, clear=True):
            with patch("google.genai.Client") as client_class:
                # Объект, который функция получает через with ... as client.
                client = client_class.return_value.__enter__.return_value
                generate = client.models.generate_content
                generate.return_value = SimpleNamespace(text=" Answer ")

                result = get_llm_response(["Fact"], "Question", mode="gemini")

                self.assertEqual(result, "Answer")
                generate.assert_called_once()
                # Проверяем, что вопрос и контекст действительно переданы в API.
                arguments = generate.call_args.kwargs
                self.assertEqual(arguments["model"], "test-model")
                self.assertIn("Контекст: Fact", arguments["contents"])
                self.assertIn("Вопрос: Question", arguments["contents"])

    def test_timeout_propagates(self):
        settings = {
            "GEMINI_API_KEY": "test-key",
            "GEMINI_MODEL_NAME": "test-model",
        }
        timeout = httpx2.ReadTimeout("Test Timeout")

        with patch.dict(os.environ, settings, clear=True):
            with patch("google.genai.Client") as client_class:
                client = client_class.return_value.__enter__.return_value
                generate = client.models.generate_content
                generate.side_effect = timeout

                with self.assertRaises(httpx2.TimeoutException) as caught:
                    get_llm_response(["Fact"], "Question", mode="gemini")

                self.assertIs(caught.exception, timeout)
                generate.assert_called_once()


if __name__ == "__main__":
    unittest.main()
