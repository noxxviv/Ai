"""آلية التطوير الذاتي وإدارة القواعد السلوكية مع الإصدار وسجل التطور."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import config
from ollama_client import OllamaClient, OllamaError


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _default_state() -> dict[str, Any]:
    return {
        "version": 1,
        "updated_at": _now_iso(),
        "rules": [],
        "history": [],
    }


def _extract_rule_heuristic(feedback: str) -> str:
    """استخلاص قاعدة سلوكية بسيط محلياً عند غياب Ollama أو تعذّر الاتصال به."""
    cleaned = re.sub(r"\s+", " ", feedback).strip()
    if not cleaned:
        return ""
    if len(cleaned) > 220:
        cleaned = cleaned[:217].rstrip() + "..."
    return f"بناءً على ملاحظة المستخدم: {cleaned}"


class EvolutionManager:
    """يدير حفظ وتحديث وحذف القواعد السلوكية في data/system_rules.json."""

    def __init__(self, rules_file: Path | str | None = None) -> None:
        self.rules_file = Path(rules_file) if rules_file is not None else config.RULES_FILE
        self.rules_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.rules_file.exists():
            self._save_state(_default_state())

    def _load_state(self) -> dict[str, Any]:
        if not self.rules_file.exists():
            return _default_state()
        try:
            data = json.loads(self.rules_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return _default_state()
        data.setdefault("version", 1)
        data.setdefault("updated_at", _now_iso())
        data.setdefault("rules", [])
        data.setdefault("history", [])
        return data

    def _save_state(self, state: dict[str, Any]) -> None:
        self.rules_file.parent.mkdir(parents=True, exist_ok=True)
        self.rules_file.write_text(
            json.dumps(state, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def get_state(self) -> dict[str, Any]:
        """يعيد الحالة الكاملة (الإصدار، القواعد، سجل التطور)."""
        return self._load_state()

    def list_rules(self) -> list[dict[str, Any]]:
        """يعيد قائمة القواعد الحالية."""
        return list(self._load_state().get("rules", []))

    def add_rule(self, rule_text: str, source_feedback: str = "") -> dict[str, Any]:
        """يضيف قاعدة جديدة، ويرفع رقم الإصدار، ويوثق التعديل في سجل التطور."""
        text = rule_text.strip()
        if not text:
            raise ValueError("نص القاعدة لا يمكن أن يكون فارغاً.")

        state = self._load_state()
        existing_ids = [int(r.get("id", 0)) for r in state["rules"]]
        next_id = max(existing_ids, default=0) + 1
        now = _now_iso()

        rule = {
            "id": next_id,
            "text": text,
            "source_feedback": source_feedback.strip(),
            "created_at": now,
        }
        state["rules"].append(rule)
        state["version"] = int(state.get("version", 1)) + 1
        state["updated_at"] = now
        state["history"].append(
            {
                "version": state["version"],
                "action": "add_rule",
                "rule_id": next_id,
                "rule_text": text,
                "feedback": source_feedback.strip(),
                "timestamp": now,
            }
        )
        self._save_state(state)
        return rule

    def delete_rule(self, rule_id: int) -> bool:
        """يحذف قاعدة بالمعرّف، ويرفع رقم الإصدار عند النجاح."""
        state = self._load_state()
        rules = state.get("rules", [])
        target = next((r for r in rules if int(r.get("id", -1)) == int(rule_id)), None)
        if target is None:
            return False

        state["rules"] = [r for r in rules if int(r.get("id", -1)) != int(rule_id)]
        now = _now_iso()
        state["version"] = int(state.get("version", 1)) + 1
        state["updated_at"] = now
        state["history"].append(
            {
                "version": state["version"],
                "action": "delete_rule",
                "rule_id": int(rule_id),
                "rule_text": target.get("text", ""),
                "timestamp": now,
            }
        )
        self._save_state(state)
        return True

    def evolve_from_feedback(
        self,
        feedback: str,
        client: OllamaClient | None = None,
        last_question: str = "",
        last_answer: str = "",
    ) -> dict[str, Any]:
        """يستخلص قاعدة سلوكية من ملاحظة المستخدم ويحفظها كإصدار جديد."""
        cleaned_feedback = feedback.strip()
        if not cleaned_feedback:
            raise ValueError("يرجى كتابة ملاحظة واضحة لاستخلاص قاعدة منها.")

        rule_text = ""
        if client is not None:
            prompt = (
                "أنت محرك تطوير ذاتي لمساعد برمجة شخصي.\n"
                "مهمتك تحويل ملاحظة المستخدم إلى قاعدة سلوكية واحدة، قصيرة، ومباشرة باللغة العربية.\n"
                "أرجع نص القاعدة فقط بدون شرح أو علامات ترقيم زائدة.\n\n"
                f"آخر سؤال: {last_question or 'غير متوفر'}\n"
                f"آخر رد: {last_answer[:500] if last_answer else 'غير متوفر'}\n"
                f"ملاحظة المستخدم: {cleaned_feedback}"
            )
            try:
                generated = client.chat(
                    messages=[
                        {"role": "system", "content": "اكتب قاعدة سلوكية واحدة مختصرة فقط."},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.2,
                )
                first_line = generated.strip().splitlines()[0].strip("-•* \t")
                if first_line:
                    rule_text = first_line
            except (OllamaError, IndexError):
                rule_text = ""

        if not rule_text:
            rule_text = _extract_rule_heuristic(cleaned_feedback)

        return self.add_rule(rule_text=rule_text, source_feedback=cleaned_feedback)

    def format_rules_for_prompt(self) -> str:
        """ينسّق القواعد الحالية لإضافتها إلى موجّه النظام."""
        state = self._load_state()
        rules = state.get("rules", [])
        if not rules:
            return ""
        lines = [
            f"قواعد التطوير الذاتي (الإصدار v{state.get('version', 1)}):"
        ]
        for rule in rules:
            lines.append(f"- [{rule['id']}] {rule['text']}")
        return "\n".join(lines)

    def format_rules_display(self) -> str:
        """ينسّق القواعد للعرض في تيليجرام أو الطرفية."""
        state = self._load_state()
        rules = state.get("rules", [])
        version = state.get("version", 1)
        if not rules:
            return f"لا توجد قواعد تطوير ذاتي بعد (الإصدار v{version})."

        lines = [f"قواعد التطوير الذاتي (الإصدار v{version}):"]
        for rule in rules:
            lines.append(f"• #{rule['id']}: {rule['text']}")
        return "\n".join(lines)
