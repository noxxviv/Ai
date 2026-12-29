from core.providers.base import ModelProvider
from core.memory import JsonMemory


class Orchestrator:
    """Routes user prompts to the configured provider and records the exchange."""

    def __init__(self, provider: ModelProvider, memory: JsonMemory) -> None:
        self.provider = provider
        self.memory = memory

    def respond(self, prompt: str) -> str:
        history = self.memory.load()
        answer = self.provider.generate(prompt=prompt, history=history)
        self.memory.append({"role": "user", "content": prompt})
        self.memory.append({"role": "assistant", "content": answer})
        return answer
