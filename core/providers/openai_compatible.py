"""Real provider adapter for any OpenAI-compatible API.

Works with: OpenAI, DeepSeek, Groq, OpenRouter, Together AI, Mistral,
and local servers (Ollama / LM Studio via their OpenAI-compatible endpoint).

Uses only the Python standard library (urllib) — no extra install needed.
"""
import json
import urllib.error
import urllib.request
from typing import Any

from core.providers.base import ModelProvider


class ProviderError(RuntimeError):
    """Raised when the API call fails."""


class OpenAICompatibleProvider(ModelProvider):
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4o-mini",
        system_prompt: str = "",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        timeout: int = 60,
        max_history: int = 20,
    ) -> None:
        if not api_key:
            raise ValueError("NOX_API_KEY is empty. Set it in .env or environment.")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.system_prompt = system_prompt
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.max_history = max_history
        # Populated after each successful call from the API's `usage` field.
        self.last_usage: dict[str, int] = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        }

    def generate(self, prompt: str, history: list[dict[str, Any]]) -> str:
        messages: list[dict[str, str]] = []
        if self.system_prompt:
            messages.append({"role": "system", "content": self.system_prompt})
        # Only send recent history to save tokens.
        for msg in history[-self.max_history:]:
            role = msg.get("role", "user")
            content = str(msg.get("content", ""))
            if role in {"user", "assistant", "system"} and content:
                messages.append({"role": role, "content": content})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }
        url = f"{self.base_url}/chat/completions"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")[:500]
            raise ProviderError(f"API error {e.code}: {body}") from e
        except urllib.error.URLError as e:
            raise ProviderError(f"Network error calling {url}: {e.reason}") from e

        usage = data.get("usage") or {}
        self.last_usage = {
            "prompt_tokens": int(usage.get("prompt_tokens", 0)),
            "completion_tokens": int(usage.get("completion_tokens", 0)),
            "total_tokens": int(usage.get("total_tokens", 0)),
        }
        try:
            return data["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, TypeError) as e:
            raise ProviderError(f"Unexpected API response: {str(data)[:500]}") from e
