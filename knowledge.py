"""قاعدة المعرفة (RAG) مبنية على SQLite + FTS5 بدون أي تبعيات ثقيلة."""

from __future__ import annotations

import hashlib
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from pypdf import PdfReader

import config

SUPPORTED_TEXT_EXTENSIONS = {
    ".txt",
    ".md",
    ".py",
    ".js",
    ".ts",
    ".tsx",
    ".jsx",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".ini",
    ".cfg",
    ".sh",
    ".bash",
    ".sql",
    ".html",
    ".css",
    ".go",
    ".rs",
    ".java",
    ".c",
    ".cpp",
    ".h",
    ".php",
    ".rb",
    ".csv",
}
SUPPORTED_EXTENSIONS = SUPPORTED_TEXT_EXTENSIONS | {".pdf"}


@dataclass(frozen=True)
class SearchResult:
    """نتيجة بحث واحدة من قاعدة المعرفة."""

    doc_id: int
    source: str
    title: str
    content: str
    score: float


def _chunk_text(text: str, chunk_size: int = 900, overlap: int = 150) -> list[str]:
    """يقسم النص إلى مقاطع متداخلة مناسبة للبحث والاسترجاع."""
    cleaned = text.strip()
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(start + chunk_size, len(cleaned))
        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(cleaned):
            break
        start = max(end - overlap, start + 1)
    return chunks


def _extract_tokens(query: str) -> list[str]:
    """يستخرج كلمات آمنة للاستعلام في SQLite FTS5."""
    raw_tokens = re.findall(r"[\w\u0600-\u06FF]+", query, flags=re.UNICODE)
    return [t for t in raw_tokens if len(t) >= 2]


class KnowledgeBase:
    """إدارة الفهرسة والبحث باستخدام SQLite وFTS5."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        self.db_path = Path(db_path) if db_path is not None else config.KNOWLEDGE_DB
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source TEXT NOT NULL,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS idx_documents_hash
                ON documents(source, content_hash)
                """
            )
            conn.execute(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS documents_fts
                USING fts5(title, content, content='documents', content_rowid='id')
                """
            )
            conn.execute(
                """
                CREATE TRIGGER IF NOT EXISTS documents_ai AFTER INSERT ON documents BEGIN
                    INSERT INTO documents_fts(rowid, title, content)
                    VALUES (new.id, new.title, new.content);
                END
                """
            )
            conn.execute(
                """
                CREATE TRIGGER IF NOT EXISTS documents_ad AFTER DELETE ON documents BEGIN
                    INSERT INTO documents_fts(documents_fts, rowid, title, content)
                    VALUES('delete', old.id, old.title, old.content);
                END
                """
            )

    def add_text(self, source: str, text: str, title: str | None = None) -> int:
        """يضيف نصاً مباشراً (مقسم إلى مقاطع) ويعيد عدد المقاطع المضافة."""
        chunks = _chunk_text(text)
        if not chunks:
            return 0

        doc_title = title or Path(source).name
        now = datetime.now(timezone.utc).isoformat()
        added = 0

        with self._connect() as conn:
            for chunk in chunks:
                content_hash = hashlib.sha256(chunk.encode("utf-8")).hexdigest()
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO documents (source, title, content, content_hash, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (source, doc_title, chunk, content_hash, now),
                )
                if cur.rowcount:
                    added += 1
        return added

    def _read_pdf(self, file_path: Path) -> str:
        reader = PdfReader(str(file_path))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(pages)

    def ingest_file(self, file_path: Path | str) -> int:
        """يفهرس ملف كود أو نص أو PDF ويعيد عدد المقاطع المضافة."""
        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(f"الملف غير موجود: {path}")

        suffix = path.suffix.lower()
        if suffix not in SUPPORTED_EXTENSIONS:
            raise ValueError(f"صيغة الملف غير مدعومة: {suffix}")

        if suffix == ".pdf":
            text = self._read_pdf(path)
        else:
            text = path.read_text(encoding="utf-8", errors="ignore")

        return self.add_text(source=str(path), text=text, title=path.name)

    def ingest_directory(self, dir_path: Path | str) -> dict[str, int]:
        """يفهرس كل الملفات المدعومة داخل مجلد بشكل تكراري."""
        root = Path(dir_path)
        if not root.is_dir():
            raise NotADirectoryError(f"المجلد غير موجود: {root}")

        files_processed = 0
        chunks_added = 0
        for file_path in root.rglob("*"):
            if not file_path.is_file():
                continue
            if any(part.startswith(".") or part == "__pycache__" for part in file_path.parts):
                continue
            if file_path.suffix.lower() in SUPPORTED_EXTENSIONS:
                added = self.ingest_file(file_path)
                files_processed += 1
                chunks_added += added
        return {"files": files_processed, "chunks": chunks_added}

    def search(self, query: str, top_k: int | None = None) -> list[SearchResult]:
        """يبحث في قاعدة المعرفة باستخدام FTS5 مع تراجع آمن إلى LIKE."""
        limit = top_k if top_k is not None else config.RAG_TOP_K
        tokens = _extract_tokens(query)
        if not tokens:
            return []

        fts_query = " OR ".join(f'"{tok}"*' for tok in tokens)
        results: list[SearchResult] = []

        with self._connect() as conn:
            try:
                rows = conn.execute(
                    """
                    SELECT d.id, d.source, d.title, d.content, bm25(documents_fts) AS rank
                    FROM documents_fts
                    JOIN documents d ON d.id = documents_fts.rowid
                    WHERE documents_fts MATCH ?
                    ORDER BY rank
                    LIMIT ?
                    """,
                    (fts_query, limit),
                ).fetchall()
                for row in rows:
                    results.append(
                        SearchResult(
                            doc_id=int(row["id"]),
                            source=str(row["source"]),
                            title=str(row["title"]),
                            content=str(row["content"]),
                            score=float(row["rank"]),
                        )
                    )
            except sqlite3.OperationalError:
                results = []

            if not results:
                like_pattern = f"%{tokens[0]}%"
                rows = conn.execute(
                    """
                    SELECT id, source, title, content
                    FROM documents
                    WHERE title LIKE ? OR content LIKE ?
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (like_pattern, like_pattern, limit),
                ).fetchall()
                for row in rows:
                    results.append(
                        SearchResult(
                            doc_id=int(row["id"]),
                            source=str(row["source"]),
                            title=str(row["title"]),
                            content=str(row["content"]),
                            score=0.0,
                        )
                    )

        return results

    def format_context(self, query: str, top_k: int | None = None) -> str:
        """يبني نص سياق RAG جاهزاً للإدراج في المحادثة."""
        hits = self.search(query, top_k=top_k)
        if not hits:
            return ""
        parts = [
            f"[{idx}] المصدر: {hit.title}\n{hit.content}"
            for idx, hit in enumerate(hits, start=1)
        ]
        return "\n\n---\n\n".join(parts)

    def stats(self) -> dict[str, int]:
        """يعيد إحصائيات بسيطة عن قاعدة المعرفة."""
        with self._connect() as conn:
            chunks = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            sources = conn.execute("SELECT COUNT(DISTINCT source) FROM documents").fetchone()[0]
        return {"chunks": int(chunks), "sources": int(sources)}
