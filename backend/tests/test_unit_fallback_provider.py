import pytest
from unittest.mock import patch, MagicMock
from backend.app.agent.providers import GeminiLLM, GroqLLM, OpenRouterLLM, get_llm
from backend.app.agent.llm_interface import MockLLM, LLMResponse
from backend.app.core.config import settings


def test_openrouter_called_as_fallback_when_gemini_fails():
    """
    Verifies that when Gemini fails and OPENROUTER_API_KEY is configured,
    the system automatically falls back to OpenRouter.
    """
    with patch.object(settings, "GEMINI_API_KEY", "fake_gemini_key"):
        with patch.object(settings, "OPENROUTER_API_KEY", "fake_openrouter_key"):
            with patch("httpx.Client.post") as mock_post:
                # 1. First call to Gemini fails with 500 or network error
                # 2. Second call to OpenRouter succeeds with 200
                gemini_fail = MagicMock(status_code=500, text="Quota exceeded")
                openrouter_ok = MagicMock(
                    status_code=200,
                    json=lambda: {"choices": [{"message": {"content": "Hello from OpenRouter fallback!"}}]}
                )
                mock_post.side_effect = [gemini_fail, openrouter_ok]

                gemini = GeminiLLM()
                response = gemini.generate_response(
                    system_prompt="You are support agent",
                    messages=[{"role": "user", "content": "Hello"}]
                )

                assert response.content == "Hello from OpenRouter fallback!"
                assert mock_post.call_count == 2


def test_fallback_to_mock_when_both_primary_and_openrouter_fail():
    """
    Verifies that if both primary provider and OpenRouter fail,
    the system gracefully falls back to deterministic MockLLM without crashing.
    """
    with patch.object(settings, "GEMINI_API_KEY", "fake_gemini_key"):
        with patch.object(settings, "OPENROUTER_API_KEY", "fake_openrouter_key"):
            with patch("httpx.Client.post") as mock_post:
                # Both fail
                mock_post.side_effect = [
                    MagicMock(status_code=500, text="Gemini error"),
                    MagicMock(status_code=500, text="OpenRouter error")
                ]

                gemini = GeminiLLM()
                response = gemini.generate_response(
                    system_prompt="You are support agent",
                    messages=[{"role": "user", "content": "Hello"}]
                )

                # MockLLM standard greeting
                assert "AI e-commerce support assistant" in response.content


def test_openrouter_fallback_trigger_on_missing_key():
    """
    Verifies that if primary provider key is not set, OpenRouter is immediately used.
    """
    with patch.object(settings, "GEMINI_API_KEY", None):
        with patch.object(settings, "OPENROUTER_API_KEY", "fake_openrouter_key"):
            with patch.object(OpenRouterLLM, "_call_api") as mock_openrouter:
                mock_openrouter.return_value = LLMResponse(content="OpenRouter rescue")

                gemini = GeminiLLM()
                response = gemini.generate_response(
                    system_prompt="Test",
                    messages=[{"role": "user", "content": "Help"}]
                )
                assert response.content == "OpenRouter rescue"
