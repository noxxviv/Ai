"""Central configuration for NOX.

Configuration comes from environment variables (optionally via a local
``.env`` file). No secrets are stored in source code.

Supported variables:
    NOX_PROVIDER      "auto" (default) | "demo" | "openai"
                      auto = use real API if NOX_API_KEY is set, else demo.
    NOX_API_KEY       Your API key (or OPENAI_API_KEY as fallback).
    NOX_BASE_URL      OpenAI-compatible base URL.
                      Default: https://api.openai.com/v1
    NOX_MODEL         Model name, e.g. gpt-4o-mini, deepseek-chat, llama-3.3-70b-versatile
    NOX_SYSTEM_PROMPT Personality / instructions for the AI.
    NOX_TEMPERATURE   0.0 - 2.0 (default 0.7)
    NOX_MAX_TOKENS    Max tokens per reply (default 2048)
    NOX_TOKEN_BUDGET  Total token budget (default 25000000 = 25M)
"""
import os
from pathlib import Path


def _load_dotenv(path: str = ".env") -> None:
    """Tiny .env loader (stdlib only) — does not override real env vars."""
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_dotenv()

APP_NAME = "NOX"
APP_VERSION = "0.2.0"

DEFAULT_PROVIDER = os.getenv("NOX_PROVIDER", "auto").lower()

API_KEY = os.getenv("NOX_API_KEY") or os.getenv("OPENAI_API_KEY") or ""
BASE_URL = os.getenv("NOX_BASE_URL", "https://api.openai.com/v1").rstrip("/")
MODEL = os.getenv("NOX_MODEL", "gpt-4o-mini")
SYSTEM_PROMPT = os.getenv(
    "NOX_SYSTEM_PROMPT",
    "You are NOX, a helpful personal AI assistant. "
    "Answer clearly and concisely. Reply in the same language the user writes in.",
)
TEMPERATURE = float(os.getenv("NOX_TEMPERATURE", "0.7"))
MAX_TOKENS = int(os.getenv("NOX_MAX_TOKENS", "2048"))

# 25 million tokens by default — override with NOX_TOKEN_BUDGET if needed.
TOKEN_BUDGET = int(os.getenv("NOX_TOKEN_BUDGET", "25000000"))

MEMORY_FILE = "data/conversations.json"
TOKEN_USAGE_FILE = "data/token_usage.json"

# Keep only the last N messages in context to save tokens.
MAX_HISTORY_MESSAGES = int(os.getenv("NOX_MAX_HISTORY", "20"))
