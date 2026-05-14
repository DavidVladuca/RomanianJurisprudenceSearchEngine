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
                query TEXT NOT NULL,
                source TEXT NOT NULL,
                fetched_at TEXT NOT NULL,
                result_count INTEGER NOT NULL,
                requested_max INTEGER NOT NULL DEFAULT 20,
                PRIMARY KEY (query, source)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS results (
                query TEXT NOT NULL,
                source TEXT NOT NULL,
                url_sursa TEXT NOT NULL,
                doc_json TEXT NOT NULL,
                PRIMARY KEY (query, source, url_sursa)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS recent_queries (
                query TEXT PRIMARY KEY,
                last_searched TEXT NOT NULL
            )
        """)


def get_cached(query: str, source: str) -> tuple[list[dict] | None, str | None, int | None]:
    """Returns (results, fetched_at, requested_max). All None if not cached or stale."""
    with _connect() as conn:
        row = conn.execute(
            "SELECT fetched_at, requested_max FROM searches WHERE query=? AND source=?",
            (query, source)
        ).fetchone()
        if not row:
            return None, None, None

        fetched_at = datetime.fromisoformat(row["fetched_at"])
        if datetime.utcnow() - fetched_at > timedelta(hours=CACHE_TTL_HOURS):
            return None, None, None

        rows = conn.execute(
            "SELECT doc_json FROM results WHERE query=? AND source=? ORDER BY rowid",
            (query, source)
        ).fetchall()
        return [json.loads(r["doc_json"]) for r in rows], row["fetched_at"], row["requested_max"]


def save_results(query: str, source: str, results: list[dict], requested_max: int):
    now = datetime.utcnow().isoformat()
    with _connect() as conn:
        conn.execute("DELETE FROM results WHERE query=? AND source=?", (query, source))
        conn.execute(
            "INSERT OR REPLACE INTO searches (query, source, fetched_at, result_count, requested_max) VALUES (?,?,?,?,?)",
            (query, source, now, len(results), requested_max)
        )
        for doc in results:
            conn.execute(
                "INSERT OR REPLACE INTO results (query, source, url_sursa, doc_json) VALUES (?,?,?,?)",
                (query, source, doc.get("url_sursa", ""), json.dumps(doc, ensure_ascii=False))
            )
        conn.execute(
            "INSERT OR REPLACE INTO recent_queries (query, last_searched) VALUES (?,?)",
            (query, now)
        )


def get_recent_searches(limit: int = 10) -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT query, last_searched FROM recent_queries ORDER BY last_searched DESC LIMIT ?",
            (limit,)
        ).fetchall()
        out = []
        for row in rows:
            q = row["query"]
            sources = conn.execute(
                "SELECT source, result_count FROM searches WHERE query=? ORDER BY source",
                (q,)
            ).fetchall()
            total = sum(s["result_count"] for s in sources)
            out.append({"query": q, "result_count": total, "last_searched": row["last_searched"]})
        return out


def invalidate(query: str, source: str | None = None):
    with _connect() as conn:
        if source:
            conn.execute("DELETE FROM searches WHERE query=? AND source=?", (query, source))
            conn.execute("DELETE FROM results WHERE query=? AND source=?", (query, source))
        else:
            conn.execute("DELETE FROM searches WHERE query=?", (query,))
            conn.execute("DELETE FROM results WHERE query=?", (query,))
            conn.execute("DELETE FROM recent_queries WHERE query=?", (query,))


def _migrate():
    with _connect() as conn:
        try:
            conn.execute("SELECT source, requested_max FROM searches LIMIT 1")
            conn.execute("SELECT source FROM results LIMIT 1")
            init_db()
        except Exception:
            conn.execute("DROP TABLE IF EXISTS searches")
            conn.execute("DROP TABLE IF EXISTS results")
            conn.execute("DROP TABLE IF EXISTS recent_queries")
            init_db()


_migrate()
