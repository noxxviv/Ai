"""بوت تيليجرام للمساعد الشخصي المحلي مع أزرار التقييم والتطوير الذاتي."""

from __future__ import annotations

import logging
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

import config
from assistant import PersonalAssistant
from ollama_client import OllamaError

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

assistant = PersonalAssistant()
_user_histories: dict[int, list[dict[str, str]]] = {}
_last_exchange: dict[int, tuple[str, str]] = {}
_awaiting_feedback: set[int] = set()


class _HealthHandler(BaseHTTPRequestHandler):
    """نقطة فحص صحة بسيطة لتوافق النشر على Render كـ Web Service."""

    def do_GET(self) -> None:  # noqa: N802
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


def _start_health_server() -> None:
    port = int(os.getenv("PORT", str(config.PORT)))
    server = HTTPServer(("0.0.0.0", port), _HealthHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    logger.info("Health server listening on 0.0.0.0:%s", port)


def _is_allowed(user_id: int | None) -> bool:
    if not config.ALLOWED_USER_IDS:
        return True
    return user_id is not None and user_id in config.ALLOWED_USER_IDS


def _feedback_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("👍 ممتاز", callback_data="fb:up"),
                InlineKeyboardButton("👎 يحتاج تحسين", callback_data="fb:down"),
            ]
        ]
    )


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not _is_allowed(update.effective_user.id if update.effective_user else None):
        return
    await update.message.reply_text(
        "مرحباً! أنا مساعدك الشخصي المحلي للبرمجة والاستخدام اليومي.\n"
        "أرسل لي أي سؤال أو كود مباشرة، واستخدم الأزرار أسفل كل رد لتقييمي وتطويري.\n\n"
        "اكتب /help لعرض جميع الأوامر."
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not _is_allowed(update.effective_user.id if update.effective_user else None):
        return
    await update.message.reply_text(
        "الأوامر المتاحة:\n"
        "/status — فحص اتصال Ollama وحالة قاعدة المعرفة\n"
        "/rules — عرض قواعد التطوير الذاتي\n"
        "/delrule <id> — حذف قاعدة برقمها\n"
        "/feedback <ملاحظة> — إضافة قاعدة سلوكية جديدة من ملاحظتك\n"
        "/ingest <مسار> — فهرسة ملف أو مجلد في قاعدة المعرفة\n"
        "/clear — مسح سياق المحادثة الحالي"
    )


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not _is_allowed(update.effective_user.id if update.effective_user else None):
        return
    health = assistant.client.health_check()
    kb_stats = assistant.knowledge.stats()
    state = assistant.evolution.get_state()
    status_text = "متصل ✅" if health["ok"] else f"غير متصل ❌ ({health.get('error', '')})"
    await update.message.reply_text(
        f"خادم Ollama: {status_text}\n"
        f"العنوان: {health['url']}\n"
        f"النموذج: {assistant.client.model}\n"
        f"قاعدة المعرفة: {kb_stats['sources']} ملف | {kb_stats['chunks']} مقطع\n"
        f"إصدار القواعد: v{state['version']} ({len(state['rules'])} قاعدة)"
    )


async def cmd_rules(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not _is_allowed(update.effective_user.id if update.effective_user else None):
        return
    await update.message.reply_text(assistant.evolution.format_rules_display())


async def cmd_delrule(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not _is_allowed(update.effective_user.id if update.effective_user else None):
        return
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("الاستخدام الصحيح: /delrule <id>")
        return
    rule_id = int(context.args[0])
    if assistant.evolution.delete_rule(rule_id):
        await update.message.reply_text(f"تم حذف القاعدة #{rule_id} بنجاح.")
    else:
        await update.message.reply_text(f"لم يتم العثور على قاعدة بالرقم #{rule_id}.")


async def cmd_feedback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user or not _is_allowed(update.effective_user.id):
        return
    note = " ".join(context.args).strip()
    if not note:
        _awaiting_feedback.add(update.effective_user.id)
        await update.message.reply_text("اكتب ملاحظتك الآن وسأحولها إلى قاعدة سلوكية جديدة.")
        return
    last_q, last_a = _last_exchange.get(update.effective_user.id, ("", ""))
    rule = assistant.evolution.evolve_from_feedback(
        feedback=note,
        client=assistant.client,
        last_question=last_q,
        last_answer=last_a,
    )
    await update.message.reply_text(f"تم تحديث سلوكي! القاعدة الجديدة #{rule['id']}:\n{rule['text']}")


async def cmd_ingest(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not _is_allowed(update.effective_user.id if update.effective_user else None):
        return
    target = " ".join(context.args).strip()
    if not target:
        await update.message.reply_text("الاستخدام الصحيح: /ingest <مسار الملف أو المجلد>")
        return
    try:
        path = Path(target)
        if path.is_dir():
            res = assistant.knowledge.ingest_directory(path)
            await update.message.reply_text(f"تمت فهرسة {res['files']} ملف ({res['chunks']} مقطع جديد).")
        else:
            added = assistant.knowledge.ingest_file(path)
            await update.message.reply_text(f"تمت فهرسة الملف ({added} مقطع جديد).")
    except Exception as exc:
        await update.message.reply_text(f"تعذرت الفهرسة: {exc}")


async def cmd_clear(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user or not _is_allowed(update.effective_user.id):
        return
    _user_histories.pop(update.effective_user.id, None)
    await update.message.reply_text("تم مسح سياق المحادثة الحالي.")


async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not update.effective_user or not _is_allowed(update.effective_user.id):
        return
    await query.answer()

    if query.data == "fb:up":
        await query.edit_message_reply_markup(reply_markup=None)
        if query.message:
            await query.message.reply_text("شكراً لتقييمك الإيجابي! 👍")
    elif query.data == "fb:down":
        _awaiting_feedback.add(update.effective_user.id)
        await query.edit_message_reply_markup(reply_markup=None)
        if query.message:
            await query.message.reply_text(
                "شكراً لملاحظتك! أرسل الآن كيف يمكنني تحسين ردي، وسأحولها إلى قاعدة سلوكية دائمة."
            )


async def on_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text or not update.effective_user:
        return
    user_id = update.effective_user.id
    if not _is_allowed(user_id):
        await update.message.reply_text("عذراً، هذا البوت خاص.")
        return

    text = update.message.text.strip()

    if user_id in _awaiting_feedback:
        _awaiting_feedback.discard(user_id)
        last_q, last_a = _last_exchange.get(user_id, ("", ""))
        rule = assistant.evolution.evolve_from_feedback(
            feedback=text,
            client=assistant.client,
            last_question=last_q,
            last_answer=last_a,
        )
        await update.message.reply_text(
            f"تم التطوير الذاتي! أضفت القاعدة #{rule['id']}:\n{rule['text']}"
        )
        return

    history = _user_histories.setdefault(user_id, [])
    try:
        answer = await assistant.areply(text, history=history)
    except OllamaError as exc:
        await update.message.reply_text(f"تعذر الاتصال بخادم Ollama:\n{exc}")
        return

    _last_exchange[user_id] = (text, answer)
    history.append({"role": "user", "content": text})
    history.append({"role": "assistant", "content": answer})
    if len(history) > 20:
        _user_histories[user_id] = history[-20:]

    if len(answer) > 4000:
        answer = answer[:3997] + "..."

    await update.message.reply_text(answer, reply_markup=_feedback_keyboard())


def main() -> None:
    if not config.TELEGRAM_TOKEN:
        raise SystemExit("خطأ: متغير البيئة TELEGRAM_TOKEN غير مضبوط.")

    _start_health_server()

    app = Application.builder().token(config.TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("rules", cmd_rules))
    app.add_handler(CommandHandler("delrule", cmd_delrule))
    app.add_handler(CommandHandler("feedback", cmd_feedback))
    app.add_handler(CommandHandler("ingest", cmd_ingest))
    app.add_handler(CommandHandler("clear", cmd_clear))
    app.add_handler(CallbackQueryHandler(on_callback, pattern="^fb:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))

    logger.info("Bot started with Ollama URL=%s, model=%s", config.OLLAMA_URL, config.OLLAMA_MODEL)
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
