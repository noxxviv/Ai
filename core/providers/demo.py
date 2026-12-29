from typing import Any

from core.providers.base import ModelProvider


class DemoProvider(ModelProvider):
    """Offline placeholder provider; replace with a real API adapter later."""

    def generate(self, prompt: str, history: list[dict[str, Any]]) -> str:
        return (
            "This is the NOX demo provider. The request was received, but no "
            "external AI model is connected yet. Your prompt was: "
            f"{prompt}"
        )
