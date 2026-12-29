from core.orchestrator import Orchestrator
from core.providers.demo import DemoProvider
from core.memory import JsonMemory


def main() -> None:
    provider = DemoProvider()
    memory = JsonMemory()
    app = Orchestrator(provider=provider, memory=memory)

    print("NOX prototype — type 'exit' to quit.")
    while True:
        try:
            prompt = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break

        if prompt.lower() in {"exit", "quit"}:
            print("Goodbye.")
            break
        if not prompt:
            continue

        response = app.respond(prompt)
        print(f"NOX: {response}")


if __name__ == "__main__":
    main()
