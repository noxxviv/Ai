from abc import ABC, abstractmethod
from typing import Any


class ModelProvider(ABC):
    """Interface implemented by each model backend."""

    @abstractmethod
    def generate(self, prompt: str, history: list[dict[str, Any]]) -> str:
        raise NotImplementedError
