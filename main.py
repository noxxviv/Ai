"""NOX — personal AI CLI.

Run:  python main.py
Commands:
    exit / quit   Leave
    /help         Show commands
    /tokens       Show token budget usage (out of 25M by default)
    /clear        Clear conversation history
    /reset-tokens Reset token counter (only if you topped up / new plan)
"""
from config import settings
from core.orchestrator import Orchestrator
from core.memory import JsonMemory
from core.providers.demo import DemoProvider
from core.providers.openai_compatible import OpenAICompatibleProvider, ProviderError
from core.token_tracker import TokenBudgetExceeded, TokenTracker


def build_provider():
    """Pick real API provider if a key is configured, else demo."""
    if settings.DEFAULT_PROVIDER == "demo":
        return DemoProvider(), "demo"
    if settings.DEFAULT_PROVIDER == "openai" or settings.API_KEY:
        if not settings.API_KEY:
            raise SystemExit(
                "NOX_PROVIDER=openai but NOX_API_KEY is empty.\n"
                "Copy .env.example to .env and fill in your API key."
            )
        provider = OpenAICompatibleProvider(
            api_key=settings.API_KEY,
            base_url=settings.BASE_URL,
            model=settings.MODEL,
            system_prompt=settings.SYSTEM_PROMPT,
            temperature=settings.TEMPERATURE,
            max_tokens=settings.MAX_TOKENS,
            max_history=settings.MAX_HISTORY_MESSAGES,
        )
        return provider, f"api ({settings.MODEL} @ {settings.BASE_URL})"
    return DemoProvider(), "demo (no API key — set NOX_API_KEY in .env)"


def main() -> None:
    provider, provider_label = build_provider()
    memory = JsonMemory()
    tracker = TokenTracker(budget=settings.TOKEN_BUDGET)
    app = Orchestrator(provider=provider, memory=memory, token_tracker=tracker)

    print(f"NOX v{settings.APP_VERSION} — provider: {provider_label}")
    print(tracker.summary())
    print("اكتب سؤالك، أو /help للأوامر، أو exit للخروج.\n")

    while True:
        try:
            prompt = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break

        if prompt.lower() in {"exit", "quit"}:
            print("Goodbye.")
            break
        if not prompt:
            continue
        if prompt == "/help":
            print("Commands: /tokens | /clear | /reset-tokens | exit")
            continue
        if prompt == "/tokens":
            print(tracker.summary())
            continue
        if prompt == "/clear":
            memory.clear()
            print("تم مسح المحادثة.")
            continue
        if prompt == "/reset-tokens":
            tracker.reset()
            print("تم تصفير عدّاد التوكنز.")
            continue

        try:
            response = app.respond(prompt)
        except TokenBudgetExceeded as e:
            print(f"\n⚠️  {e}")
            break
        except ProviderError as e:
            print(f"\n❌ خطأ من الـ API: {e}")
            continue

        print(f"NOX: {response}")
        usage = getattr(provider, "last_usage", {}) or {}
        if usage.get("total_tokens"):
            print(f"  ↳ tokens this reply: {usage['total_tokens']:,} "
                  f"(total used: {tracker.used:,})")


if __name__ == "__main__":
    main()
