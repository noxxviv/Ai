"""اختبارات بسيطة لقاعدة المعرفة (knowledge.py)."""

from pathlib import Path

from knowledge import KnowledgeBase


def test_ingest_and_search_text_and_code(tmp_path: Path) -> None:
    db_path = tmp_path / "knowledge.db"
    kb = KnowledgeBase(db_path=db_path)

    note_file = tmp_path / "notes.md"
    note_file.write_text(
        "ملاحظة مهمة حول إعداد خادم Ollama على Google Colab واستخدام qwen2.5-coder.",
        encoding="utf-8",
    )

    code_file = tmp_path / "sample.py"
    code_file.write_text(
        "def calculate_fibonacci(n: int) -> int:\n"
        "    if n <= 1:\n"
        "        return n\n"
        "    return calculate_fibonacci(n - 1) + calculate_fibonacci(n - 2)\n",
        encoding="utf-8",
    )

    assert kb.ingest_file(note_file) == 1
    assert kb.ingest_file(code_file) == 1
    # إعادة الفهرسة لا تكرر نفس المقاطع
    assert kb.ingest_file(code_file) == 0

    stats = kb.stats()
    assert stats["sources"] == 2
    assert stats["chunks"] == 2

    hits_ar = kb.search("Ollama")
    assert len(hits_ar) >= 1
    assert hits_ar[0].title == "notes.md"

    hits_code = kb.search("fibonacci")
    assert len(hits_code) >= 1
    assert hits_code[0].title == "sample.py"
    assert "sample.py" in kb.format_context("fibonacci")
