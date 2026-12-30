"""Token budget tracker — designed for a 25M-token API plan.

Tracks cumulative usage across sessions in a small JSON file and warns
before the budget runs out. When the provider returns exact usage numbers
(OpenAI-compatible APIs do), those are used; otherwise we fall back to a
rough estimate (~4 chars per token for English, similar for Arabic).
"""
import json
from pathlib import Path

from config.settings import TOKEN_BUDGET, TOKEN_USAGE_FILE


class TokenBudgetExceeded(RuntimeError):
    """Raised when a request would exceed the remaining token budget."""


def estimate_tokens(text: str) -> int:
    """Rough token estimate when the API does not report exact usage."""
    if not text:
        return 0
    # Try tiktoken if installed (exact for OpenAI models), else heuristic.
    try:
        import tiktoken  # type: ignore

        return len(tiktoken.get_encoding("cl100k_base").encode(text))
    except Exception:
        return max(1, len(text) // 4)


class TokenTracker:
    def __init__(
        self,
        budget: int = TOKEN_BUDGET,
        usage_file: str = TOKEN_USAGE_FILE,
    ) -> None:
        self.budget = budget
        self.usage_file = Path(usage_file)
        self.used = self._load()

    def _load(self) -> int:
        if not self.usage_file.exists():
            return 0
        try:
            data = json.loads(self.usage_file.read_text(encoding="utf-8"))
            return int(data.get("used_tokens", 0))
        except (json.JSONDecodeError, OSError, ValueError):
            return 0

    def _save(self) -> None:
        self.usage_file.parent.mkdir(parents=True, exist_ok=True)
        self.usage_file.write_text(
            json.dumps({"used_tokens": self.used, "budget": self.budget}, indent=2),
            encoding="utf-8",
        )

    @property
    def remaining(self) -> int:
        return max(0, self.budget - self.used)

    @property
    def percent_used(self) -> float:
        return (self.used / self.budget * 100) if self.budget else 0.0

    def can_afford(self, estimated_tokens: int) -> bool:
        return self.used + estimated_tokens <= self.budget

    def check_or_raise(self, estimated_tokens: int) -> None:
        if not self.can_afford(estimated_tokens):
            raise TokenBudgetExceeded(
                f"Token budget exceeded: used {self.used:,} / {self.budget:,} "
                f"({self.percent_used:.1f}%). Remaining: {self.remaining:,}. "
                "Reset with /reset-tokens or increase NOX_TOKEN_BUDGET."
            )

    def add(self, prompt_tokens: int, completion_tokens: int) -> int:
        total = int(prompt_tokens) + int(completion_tokens)
        self.used += total
        self._save()
        return total

    def reset(self) -> None:
        self.used = 0
        self._save()

    def summary(self) -> str:
        return (
            f"Tokens: used {self.used:,} / {self.budget:,} "
            f"({self.percent_used:.2f}%) — remaining {self.remaining:,}"
        )
