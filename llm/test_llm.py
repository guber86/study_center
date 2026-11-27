import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import httpx2

from llm.llm import get_llm_response

class TestLLM(unittest.TestCase):
    def missing_key_does_not_create_client(self):
        with patch.dict(os.environ, {}, clear=True):
            with patch("google.genai.Client") as client_class:
                with self.assertRaisesRegex(ValueError, "API key"):
                    get_llm_response(["Fact"], "Question", mode="gemini")

                client_class.assert_not_called()

    def test_returns_mode_answer(self):
        settings = {
            "GEMINI_API_KEY": "test-key",
            "GEMINI_MODEL_NAME": "test-model",
        }

        with patch.dict(os.environ, settings, clear=True):
            with patch("google.genai.Client") as client_class:
                client = client_class.return_value.__enter__.return_value
                generate = client.model.generate_content
                generate.return_value = SimpleNamespace(text = " Answer ")

                result = get_llm_response(["Fact"], "Question", mode="gemini")

                self.assertEqual(result, 'Answer')
                generate.assert_called_once()

    def test_timeout_propagates(self):
        setings = {
            "GEMINI_API_KEY": "test-key",
            "GEMINI_MODEL_NAME": "test-model",
        }

        with patch.dict(os.environ, setings, clear=True):
            with patch("google.genai.Client") as client_class:
                client = client_class.return_value.__enter__.return_value
                client.model.generate_content.side_effect = (
                    httpx2.ReadTimeout("Test Timeout")
                )

                with self.assertRaises(httpx2.TimeoutException):
                    get_llm_response(["Fact"], "Question", mode="gemini")
