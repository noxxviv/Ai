"""منطق المساعد الموحّد: يدمج موجّه النظام + قواعد التطوير الذاتي + سياق RAG."""

from __future__ import annotations

import config
from evolution import EvolutionManager
from knowledge import KnowledgeBase
from ollama_client import OllamaClient


class PersonalAssistant:
    """واجهة موحّدة تُستخدم من bot.py وcli.py."""

    def __init__(
        self,
        client: OllamaClient | None = None,
        knowledge: KnowledgeBase | None = None,
        evolution: EvolutionManager | None = None,
    ) -> None:
        self.client = client or OllamaClient()
        self.knowledge = knowledge or KnowledgeBase()
        self.evolution = evolution or EvolutionManager()

    def build_system_prompt(self, user_message: str) -> str:
        """يبني موجّه النظام النهائي متضمناً القواعد السلوكية وسياق قاعدة المعرفة."""
        sections = [config.BASE_SYSTEM_PROMPT]

        rules_block = self.evolution.format_rules_for_prompt()
        if rules_block:
            sections.append(rules_block)

        rag_context = self.knowledge.format_context(user_message)
        if rag_context:
            sections.append(
                "مقاطع مسترجعة من قاعدة المعرفة المحلية قد تساعد في الإجابة:\n\n"
                f"{rag_context}"
            )

        return "\n\n".join(sections)

    def _build_messages(
        self,
        user_message: str,
        history: list[dict[str, str]] | None = None,
    ) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = [
            {"role": "system", "content": self.build_system_prompt(user_message)}
        ]
        if history:
            messages.extend(history[-10:])
        messages.append({"role": "user", "content": user_message})
        return messages

    def reply(
        self,
        user_message: str,
        history: list[dict[str, str]] | None = None,
    ) -> str:
        """رد متزامن مناسب لواجهة cli.py."""
        messages = self._build_messages(user_message, history=history)
        return self.client.chat(messages)

    async def areply(
        self,
        user_message: str,
        history: list[dict[str, str]] | None = None,
    ) -> str:
        """رد غير متزامن مناسب لبوت تيليجرام."""
        messages = self._build_messages(user_message, history=history)
        return await self.client.achat(messages)
