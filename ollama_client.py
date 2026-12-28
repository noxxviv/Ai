"""عميل خفيف للاتصال المباشر بخادم Ollama عبر httpx فقط."""

from __future__ import annotations

from typing import Any

import httpx

import config


class OllamaError(RuntimeError):
    """خطأ يحدث أثناء الاتصال بخادم Ollama."""


class OllamaClient:
    """واجهة بسيطة للتخاطب مع نقاط نهاية Ollama HTTP API."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float | None = None,
    ) -> None:
        self.base_url = (base_url or config.OLLAMA_URL).rstrip("/")
        self.model = model or config.OLLAMA_MODEL
        self.timeout = timeout if timeout is not None else config.OLLAMA_TIMEOUT

    def health_check(self) -> dict[str, Any]:
        """يتحقق من أن خادم Ollama متاح ويعيد قائمة النماذج المثبتة."""
        try:
            with httpx.Client(timeout=15.0) as client:
                response = client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
                data = response.json()
                models = [m.get("name", "") for m in data.get("models", [])]
                return {"ok": True, "url": self.base_url, "models": models}
        except httpx.HTTPError as exc:
            return {"ok": False, "url": self.base_url, "error": str(exc), "models": []}

    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.3,
    ) -> str:
        """يرسل محادثة متزامنة إلى /api/chat ويعيد نص الرد."""
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature},
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(f"{self.base_url}/api/chat", json=payload)
                response.raise_for_status()
                data = response.json()
                return data.get("message", {}).get("content", "").strip()
        except httpx.HTTPError as exc:
            raise OllamaError(f"فشل الاتصال بخادم Ollama ({self.base_url}): {exc}") from exc

    async def achat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.3,
    ) -> str:
        """يرسل محادثة غير متزامنة إلى /api/chat (مناسبة لبوت تيليجرام)."""
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature},
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(f"{self.base_url}/api/chat", json=payload)
                response.raise_for_status()
                data = response.json()
                return data.get("message", {}).get("content", "").strip()
        except httpx.HTTPError as exc:
            raise OllamaError(f"فشل الاتصال بخادم Ollama ({self.base_url}): {exc}") from exc
