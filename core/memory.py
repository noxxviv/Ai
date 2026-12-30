import json
from pathlib import Path
from typing import Any

from config.settings import MEMORY_FILE


class JsonMemory:
    """Small local JSON history store for prototyping; not encrypted."""

    def __init__(self, path: str = MEMORY_FILE) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []

    def append(self, message: dict[str, str]) -> None:
        history = self.load()
        history.append(message)
        self.path.write_text(
            json.dumps(history, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def clear(self) -> None:
        if self.path.exists():
            self.path.unlink()
