import json
import httpx
from typing import List, Dict, Any, Optional
from backend.app.core.config import settings
from backend.app.core.logging_config import logger
from backend.app.agent.llm_interface import BaseLLM, MockLLM, LLMResponse, ToolCall


def fallback_handler(
    system_prompt: str,
    messages: List[Dict[str, str]],
    tools_schema: Optional[List[Dict[str, Any]]] = None,
    failed_provider: str = "Primary"
) -> LLMResponse:
    """
    Tiered fallback strategy:
    1. If OpenRouter API key is configured, fallback to OpenRouter first.
    2. If OpenRouter is unconfigured or fails, fallback to deterministic MockLLM.
    """
    if settings.OPENROUTER_API_KEY and failed_provider != "openrouter":
        logger.warning(f"{failed_provider} LLM failed or unconfigured. Triggering fallback to OpenRouter API...")
        try:
            openrouter = OpenRouterLLM()
            res = openrouter._call_api(system_prompt, messages, tools_schema)
            if res:
                return res
        except Exception as e:
            logger.error(f"OpenRouter fallback also failed: {e}")

    logger.info(f"{failed_provider} falling back to deterministic MockLLM.")
    return MockLLM().generate_response(system_prompt, messages, tools_schema)


class OpenRouterLLM(BaseLLM):
    """
    OpenRouter API provider (serves as primary or automatic resilient fallback).
    Connects to hundreds of models via OpenRouter's OpenAI-compatible completions endpoint.
    """
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or settings.OPENROUTER_API_KEY
        self.model = model or settings.OPENROUTER_MODEL
        self.endpoint = "https://openrouter.ai/api/v1/chat/completions"

    def _call_api(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        tools_schema: Optional[List[Dict[str, Any]]] = None
    ) -> Optional[LLMResponse]:
        if not self.api_key:
            return None

        chat_msgs = [{"role": "system", "content": system_prompt}]
        for m in messages:
            role = m.get("role", "user")
            # OpenRouter expects user / assistant / system
            if role == "tool":
                role = "user"
            chat_msgs.append({"role": role, "content": str(m.get("content", ""))})

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": "http://localhost:8000",
            "X-Title": "AI E-Commerce Support Platform",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": chat_msgs,
            "temperature": 0.2
        }

        with httpx.Client(timeout=35.0) as client:
            res = client.post(self.endpoint, headers=headers, json=payload)
            if res.status_code == 200:
                data = res.json()
                choices = data.get("choices", [])
                if choices:
                    content = choices[0].get("message", {}).get("content", "")
                    return LLMResponse(content=content)
            else:
                logger.error(f"OpenRouter returned status {res.status_code}: {res.text}")
        return None

    def generate_response(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        tools_schema: Optional[List[Dict[str, Any]]] = None
    ) -> LLMResponse:
        try:
            res = self._call_api(system_prompt, messages, tools_schema)
            if res:
                return res
        except Exception as e:
            logger.error(f"Error calling OpenRouter LLM: {e}")

        return MockLLM().generate_response(system_prompt, messages, tools_schema)


class GeminiLLM(BaseLLM):
    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-2.5-flash"):
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.model = model

    def _build_contents(self, messages: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        contents: List[Dict[str, Any]] = []
        for msg in messages:
            raw_role = msg.get("role", "user")
            role = "user" if raw_role in ["user", "tool", "system"] else "model"
            text = str(msg.get("content", "")).strip()
            if not text:
                continue
            if raw_role == "system":
                text = f"[System Context]: {text}"
            elif raw_role == "tool":
                text = f"[Tool Output]: {text}"

            if contents and contents[-1]["role"] == role:
                contents[-1]["parts"][0]["text"] += f"\n\n{text}"
            else:
                contents.append({"role": role, "parts": [{"text": text}]})

        # Gemini requires contents to start with 'user'
        if contents and contents[0]["role"] == "model":
            contents.insert(0, {"role": "user", "parts": [{"text": "Hello"}]})
        return contents

    def generate_response(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        tools_schema: Optional[List[Dict[str, Any]]] = None
    ) -> LLMResponse:
        if not self.api_key:
            return fallback_handler(system_prompt, messages, tools_schema, failed_provider="Gemini")

        models_to_try = [self.model, "gemini-2.0-flash"]
        contents = self._build_contents(messages)

        payload: Dict[str, Any] = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": {"temperature": 0.4}
        }
        if tools_schema:
            payload["tools"] = [{"function_declarations": tools_schema}]

        for model_name in models_to_try:
            endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={self.api_key}"
            try:
                with httpx.Client(timeout=30.0) as client:
                    res = client.post(endpoint, json=payload)
                    if res.status_code == 200:
                        data = res.json()
                        candidates = data.get("candidates", [])
                        if candidates:
                            parts = candidates[0].get("content", {}).get("parts", [])
                            text_parts: List[str] = []
                            tool_calls: List[ToolCall] = []
                            for part in parts:
                                if "text" in part:
                                    text_parts.append(part["text"])
                                if "functionCall" in part:
                                    fc = part["functionCall"]
                                    tool_calls.append(ToolCall(
                                        name=fc.get("name", ""),
                                        arguments=fc.get("args", {}) or {}
                                    ))
                            return LLMResponse(
                                content="\n".join(text_parts).strip(),
                                tool_calls=tool_calls
                            )
                    else:
                        logger.error(f"Gemini API ({model_name}) returned status {res.status_code}: {res.text}")
                        if res.status_code not in (404, 400):
                            break
            except Exception as e:
                logger.error(f"Error calling Gemini LLM ({model_name}): {e}")

        return fallback_handler(system_prompt, messages, tools_schema, failed_provider="Gemini")


class GroqLLM(BaseLLM):
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.GROQ_API_KEY
        self.endpoint = "https://api.groq.com/openai/v1/chat/completions"

    def generate_response(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        tools_schema: Optional[List[Dict[str, Any]]] = None
    ) -> LLMResponse:
        if not self.api_key:
            return fallback_handler(system_prompt, messages, tools_schema, failed_provider="Groq")

        try:
            chat_msgs = [{"role": "system", "content": system_prompt}] + messages
            headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
            payload = {
                "model": "llama-3.1-70b-versatile",
                "messages": chat_msgs,
                "temperature": 0.2
            }
            with httpx.Client(timeout=30.0) as client:
                res = client.post(self.endpoint, headers=headers, json=payload)
                if res.status_code == 200:
                    data = res.json()
                    choice = data.get("choices", [{}])[0]
                    content = choice.get("message", {}).get("content", "")
                    return LLMResponse(content=content)
                else:
                    logger.error(f"Groq API returned status {res.status_code}: {res.text}")
        except Exception as e:
            logger.error(f"Error calling Groq LLM: {e}")

        return fallback_handler(system_prompt, messages, tools_schema, failed_provider="Groq")


class OllamaLLM(BaseLLM):
    def __init__(self, base_url: Optional[str] = None):
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")

    def generate_response(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        tools_schema: Optional[List[Dict[str, Any]]] = None
    ) -> LLMResponse:
        try:
            chat_msgs = [{"role": "system", "content": system_prompt}] + messages
            payload = {
                "model": "llama3",
                "messages": chat_msgs,
                "stream": False
            }
            with httpx.Client(timeout=45.0) as client:
                res = client.post(f"{self.base_url}/api/chat", json=payload)
                if res.status_code == 200:
                    data = res.json()
                    content = data.get("message", {}).get("content", "")
                    return LLMResponse(content=content)
        except Exception as e:
            logger.error(f"Error calling Ollama LLM: {e}")

        return fallback_handler(system_prompt, messages, tools_schema, failed_provider="Ollama")


def get_llm() -> BaseLLM:
    provider = settings.LLM_PROVIDER.lower().strip()
    if provider == "gemini":
        return GeminiLLM()
    elif provider == "groq":
        return GroqLLM()
    elif provider == "ollama":
        return OllamaLLM()
    elif provider == "openrouter":
        return OpenRouterLLM()
    return MockLLM()

