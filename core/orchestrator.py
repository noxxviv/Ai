from core.providers.base import ModelProvider
from core.memory import JsonMemory
from core.token_tracker import TokenTracker, estimate_tokens


class Orchestrator:
    """Routes user prompts to the configured provider and records the exchange."""

    def __init__(
        self,
        provider: ModelProvider,
        memory: JsonMemory,
        token_tracker: TokenTracker | None = None,
    ) -> None:
        self.provider = provider
        self.memory = memory
        self.token_tracker = token_tracker

    def respond(self, prompt: str) -> str:
        history = self.memory.load()

        # Pre-flight budget check (estimated input + max output).
        if self.token_tracker is not None:
            estimated = estimate_tokens(prompt) + 2048
            self.token_tracker.check_or_raise(estimated)

        answer = self.provider.generate(prompt=prompt, history=history)

        # Record exact usage if the provider reported it, else estimate.
        if self.token_tracker is not None:
            usage = getattr(self.provider, "last_usage", None) or {}
            if usage.get("total_tokens"):
                self.token_tracker.add(
                    int(usage.get("prompt_tokens", 0)),
                    int(usage.get("completion_tokens", 0)),
                )
            else:
                self.token_tracker.add(
                    estimate_tokens(prompt), estimate_tokens(answer)
                )

        self.memory.append({"role": "user", "content": prompt})
        self.memory.append({"role": "assistant", "content": answer})
        return answer
