"""واجهة طرفية (CLI) لتجربة المساعد الشخصي محلياً."""

from __future__ import annotations

import sys

from assistant import PersonalAssistant
from ollama_client import OllamaError


HELP_TEXT = """الأوامر المتاحة:
  /help              عرض هذه المساعدة
  /status            فحص الاتصال بـ Ollama وحالة قاعدة المعرفة
  /rules             عرض قواعد التطوير الذاتي الحالية
  /delrule <id>      حذف قاعدة حسب رقمها
  /feedback <note>   تحويل ملاحظتك إلى قاعدة سلوكية جديدة
  /ingest <path>     فهرسة ملف أو مجلد داخل قاعدة المعرفة (RAG)
  /exit              الخروج
"""


def main() -> None:
    assistant = PersonalAssistant()
    history: list[dict[str, str]] = []
    last_question = ""
    last_answer = ""

    print("مرحباً بك في المساعد الشخصي المحلي (Ollama).")
    print("اكتب /help لعرض الأوامر المتاحة أو /exit للخروج.\n")

    while True:
        try:
            user_input = input("أنت > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nإلى اللقاء!")
            break

        if not user_input:
            continue

        if user_input in {"/exit", "/quit"}:
            print("إلى اللقاء!")
            break

        if user_input == "/help":
            print(HELP_TEXT)
            continue

        if user_input == "/status":
            health = assistant.client.health_check()
            kb_stats = assistant.knowledge.stats()
            state = assistant.evolution.get_state()
            status = "متصل" if health["ok"] else f"غير متصل ({health.get('error', '')})"
            print(f"Ollama: {status} | العنوان: {health['url']} | النموذج: {assistant.client.model}")
            if health["models"]:
                print(f"النماذج المتاحة: {', '.join(health['models'])}")
            print(f"قاعدة المعرفة: {kb_stats['sources']} ملف | {kb_stats['chunks']} مقطع")
            print(f"القواعد: v{state['version']} ({len(state['rules'])} قاعدة)")
            continue

        if user_input == "/rules":
            print(assistant.evolution.format_rules_display())
            continue

        if user_input.startswith("/delrule"):
            parts = user_input.split(maxsplit=1)
            if len(parts) < 2 or not parts[1].strip().isdigit():
                print("الاستخدام الصحيح: /delrule <id>")
                continue
            rule_id = int(parts[1].strip())
            if assistant.evolution.delete_rule(rule_id):
                print(f"تم حذف القاعدة #{rule_id}.")
            else:
                print(f"لم يتم العثور على قاعدة بالرقم #{rule_id}.")
            continue

        if user_input.startswith("/feedback"):
            note = user_input[len("/feedback"):].strip()
            if not note:
                print("الاستخدام الصحيح: /feedback <ملاحظتك>")
                continue
            rule = assistant.evolution.evolve_from_feedback(
                feedback=note,
                client=assistant.client,
                last_question=last_question,
                last_answer=last_answer,
            )
            print(f"تمت إضافة قاعدة جديدة #{rule['id']}: {rule['text']}")
            continue

        if user_input.startswith("/ingest"):
            target = user_input[len("/ingest"):].strip()
            if not target:
                print("الاستخدام الصحيح: /ingest <مسار الملف أو المجلد>")
                continue
            try:
                from pathlib import Path

                path = Path(target)
                if path.is_dir():
                    res = assistant.knowledge.ingest_directory(path)
                    print(f"تمت فهرسة {res['files']} ملف ({res['chunks']} مقطع جديد).")
                else:
                    added = assistant.knowledge.ingest_file(path)
                    print(f"تمت فهرسة الملف ({added} مقطع جديد).")
            except Exception as exc:
                print(f"تعذرت الفهرسة: {exc}")
            continue

        try:
            answer = assistant.reply(user_input, history=history)
        except OllamaError as exc:
            print(f"\n[خطأ] {exc}\n", file=sys.stderr)
            continue

        print(f"\nالمساعد > {answer}\n")
        last_question = user_input
        last_answer = answer
        history.append({"role": "user", "content": user_input})
        history.append({"role": "assistant", "content": answer})


if __name__ == "__main__":
    main()
