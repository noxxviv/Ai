"""إعدادات المشروع وتحميل متغيرات البيئة."""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")
OLLAMA_TIMEOUT = float(os.getenv("OLLAMA_TIMEOUT", "120"))

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
_raw_allowed = os.getenv("ALLOWED_USER_IDS", "").strip()
ALLOWED_USER_IDS: set[int] = {
    int(uid.strip()) for uid in _raw_allowed.split(",") if uid.strip().isdigit()
}

RULES_FILE = Path(os.getenv("RULES_FILE", DATA_DIR / "system_rules.json"))
KNOWLEDGE_DB = Path(os.getenv("KNOWLEDGE_DB", DATA_DIR / "knowledge.db"))
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "4"))

PORT = int(os.getenv("PORT", "10000"))

BASE_SYSTEM_PROMPT = (
    "أنت مساعد شخصي ذكي ومتخصص في البرمجة والاستخدام اليومي، تعمل محلياً بالكامل عبر Ollama.\n"
    "التزم بالتعليمات التالية:\n"
    "1. أجب دائماً باللغة العربية الواضحة والمنظمة.\n"
    "2. اكتب الأكواد، الأوامر، وأسماء الدوال والمتغيرات بالإنجليزية بدقة.\n"
    "3. كن مباشراً وعملياً، وقدّم أمثلة واضحة عند الحاجة.\n"
    "4. إذا لم تتوفر معلومة كافية في قاعدة المعرفة، صرّح بذلك بوضوح ولا تخترع تفاصيل."
)
