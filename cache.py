import sqlite3
import json
import os
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache.db")
CACHE_TTL_HOURS = 24


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS searches (
                query TEXT PRIMARY KEY,
                fetched_at TEXT NOT NULL,
                result_count INTEGER NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS results (
                query TEXT NOT NULL,
                url_sursa TEXT NOT NULL,
                doc_json TEXT NOT NULL,
                PRIMARY KEY (query, url_sursa)
            )
        """)


def get_cached(query: str) -> tuple[list[dict] | None, str | None]:
    """Return (results, fetched_at) if cache is fresh, else (None, None)."""
    with _connect() as conn:
        row = conn.execute(
            "SELECT fetched_at, result_count FROM searches WHERE query = ?",
            (query,)
        ).fetchone()
        if not row:
            return None, None

        fetched_at = datetime.fromisoformat(row["fetched_at"])
        if datetime.utcnow() - fetched_at > timedelta(hours=CACHE_TTL_HOURS):
            return None, None

        rows = conn.execute(
            "SELECT doc_json FROM results WHERE query = ? ORDER BY rowid",
            (query,)
        ).fetchall()
        docs = [json.loads(r["doc_json"]) for r in rows]
        return docs, row["fetched_at"]


def save_results(query: str, results: list[dict]):
    now = datetime.utcnow().isoformat()
    with _connect() as conn:
        conn.execute("DELETE FROM results WHERE query = ?", (query,))
        conn.execute(
            "INSERT OR REPLACE INTO searches (query, fetched_at, result_count) VALUES (?, ?, ?)",
            (query, now, len(results))
        )
        for doc in results:
            conn.execute(
                "INSERT OR REPLACE INTO results (query, url_sursa, doc_json) VALUES (?, ?, ?)",
                (query, doc.get("url_sursa", ""), json.dumps(doc, ensure_ascii=False))
            )


def get_recent_searches(limit: int = 10) -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT query, fetched_at, result_count FROM searches ORDER BY fetched_at DESC LIMIT ?",
            (limit,)
        ).fetchall()
        return [dict(r) for r in rows]


def invalidate(query: str):
    with _connect() as conn:
        conn.execute("DELETE FROM searches WHERE query = ?", (query,))
        conn.execute("DELETE FROM results WHERE query = ?", (query,))


init_db()
