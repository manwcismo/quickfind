"""Core indexing and search for QuickFind (stdlib only)."""
from __future__ import annotations

import os
import re
import sqlite3
import time
from pathlib import Path

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", ".idea"}
TEXT_EXTS = {
    ".txt", ".md", ".mdx", ".rst", ".tex", ".py", ".js", ".jsx", ".ts",
    ".tsx", ".vue", ".html", ".htm", ".css", ".scss", ".json", ".toml",
    ".yaml", ".yml", ".ini", ".cfg", ".conf", ".csv", ".tsv", ".log",
    ".xml", ".sh", ".bash", ".zsh", ".fish", ".ps1", ".bat", ".cmd",
    ".c", ".h", ".cpp", ".hpp", ".java", ".go", ".rs", ".rb", ".php",
    ".sql", ".swift", ".kt", ".lua", ".pl", ".r", ".jl", ".ex", ".erl",
}
# Common extensionless text files, matched by lower-cased file name.
TEXT_NAMES = {
    "makefile", "dockerfile", "license", "licence", "readme", "changelog",
    "authors", "notice", "todo", ".gitignore", ".gitattributes",
    ".editorconfig", "cmakelists.txt",
}
DEFAULT_MAX_BYTES = 1_000_000


def _connect(db_path: str | Path, create: bool = False) -> sqlite3.Connection:
    """Open the index DB.

    With ``create=False`` (search/stats) a missing DB is an error instead
    of silently creating an empty one and reporting "0 hits".
    """
    db_path = Path(db_path).expanduser()
    if not create and not db_path.exists():
        raise FileNotFoundError(
            f"index not found: {db_path} "
            "(run `quickfind index <folder>` first)")
    if create and db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE IF NOT EXISTS files(
            path TEXT PRIMARY KEY, name TEXT, ext TEXT, size INTEGER,
            mtime REAL, content TEXT, is_text INTEGER NOT NULL DEFAULT 0)"""
    )
    # Migrate indexes built before the is_text column existed, so empty
    # text files count as text files in stats (content != '' missed them).
    cols = {r[1] for r in conn.execute("PRAGMA table_info(files)")}
    if "is_text" not in cols:
        conn.execute(
            "ALTER TABLE files ADD COLUMN is_text INTEGER NOT NULL DEFAULT 0")
        conn.execute("UPDATE files SET is_text = 1 WHERE content != ''")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_name ON files(name)")
    return conn


def build_index(root: str | Path, db_path: str | Path,
                max_bytes: int = DEFAULT_MAX_BYTES) -> dict:
    """Walk *root*, index file names and text content into SQLite."""
    if max_bytes < 0:
        raise ValueError("max_bytes must not be negative")
    root = Path(root).expanduser().resolve()
    if not root.is_dir():
        raise NotADirectoryError(f"not a directory: {root}")
    start = time.perf_counter()
    conn = _connect(db_path, create=True)
    count = text_count = 0
    rows = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            p = Path(dirpath) / fn
            try:
                st = p.stat()
            except OSError:
                continue
            content = ""
            is_text = 0
            if (p.suffix.lower() in TEXT_EXTS or fn.lower() in TEXT_NAMES) \
                    and st.st_size <= max_bytes:
                try:
                    content = p.read_text(encoding="utf-8", errors="ignore")
                    is_text = 1
                    text_count += 1
                except OSError:
                    content = ""
            rows.append((str(p), fn, p.suffix.lower(), st.st_size,
                         st.st_mtime, content, is_text))
            count += 1
    # Replace the old index only once the walk succeeded, so a failed
    # re-index does not leave an empty database behind.
    try:
        conn.execute("DELETE FROM files")
        conn.executemany(
            "INSERT OR REPLACE INTO files VALUES (?,?,?,?,?,?,?)", rows)
        conn.commit()
    finally:
        conn.close()
    return {"files": count, "text_files": text_count, "root": str(root),
            "db": str(db_path),
            "seconds": round(time.perf_counter() - start, 3)}


def _snippet(content: str, query: str, regex: bool, width: int = 120) -> str:
    if not content:
        return ""
    m = (re.search(query, content, re.IGNORECASE) if regex
         else re.search(re.escape(query), content, re.IGNORECASE))
    if not m:
        return content[:width].replace("\n", " ")
    lo = max(0, m.start() - width // 2)
    hi = min(len(content), m.end() + width // 2)
    return ("…" if lo else "") + content[lo:hi].replace("\n", " ") + \
        ("…" if hi < len(content) else "")


def search(db_path: str | Path, query: str, regex: bool = False,
           content: bool = False, limit: int = 50) -> dict:
    """Search file names (and optionally content). Returns hits + timing."""
    if not query:
        raise ValueError("query must not be empty")
    if limit < 0:
        raise ValueError("limit must not be negative")
    pattern = None
    if regex:
        pattern = re.compile(query, re.IGNORECASE)  # may raise re.error
    start = time.perf_counter()
    conn = _connect(db_path)
    rows = conn.execute("SELECT * FROM files").fetchall()
    conn.close()
    hits = []
    q = query.lower()
    for r in rows:
        name_hit = bool(pattern.search(r["name"])) if regex \
            else q in r["name"].lower()
        content_hit = False
        if content and r["content"]:
            content_hit = bool(pattern.search(r["content"])) if regex \
                else q in r["content"].lower()
        if name_hit or content_hit:
            hits.append({
                "path": r["path"], "name": r["name"], "ext": r["ext"],
                "size": r["size"],
                "matched": "name" if name_hit else "content",
                "snippet": _snippet(r["content"], query, regex)
                if content_hit else "",
            })
    hits.sort(key=lambda h: (h["matched"] != "name", h["name"].lower()))
    elapsed_ms = (time.perf_counter() - start) * 1000
    return {"query": query, "total": len(hits), "hits": hits[:limit],
            "elapsed_ms": round(elapsed_ms, 2)}


def stats(db_path: str | Path) -> dict:
    conn = _connect(db_path)
    total = conn.execute("SELECT COUNT(*) FROM files").fetchone()[0]
    text = conn.execute(
        "SELECT COUNT(*) FROM files WHERE is_text").fetchone()[0]
    size = conn.execute(
        "SELECT COALESCE(SUM(size),0) FROM files").fetchone()[0]
    conn.close()
    return {"files": total, "text_files": text, "total_bytes": size}
