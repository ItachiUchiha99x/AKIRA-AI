"""Database layer for AKIRA AI using SQLite with repository abstraction for PostgreSQL migration."""
from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from .config import settings


def _sqlite_path_from_url(url: str) -> str:
    if url.startswith("sqlite:///"):
        return url[len("sqlite:///"):]
    return "./akira_memory.db"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class MemoryRepository:
    """SQLite-backed persistence repository designed to swap cleanly to PostgreSQL/asyncpg."""

    def __init__(self, database_url: Optional[str] = None) -> None:
        self.database_url = database_url or settings.database_url
        self.is_sqlite = self.database_url.startswith("sqlite:")
        self.db_path = _sqlite_path_from_url(self.database_url)
        if self.is_sqlite and self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    model TEXT NOT NULL,
                    system_prompt TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('system','user','assistant')),
                    content TEXT NOT NULL,
                    model TEXT,
                    tokens_est INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS memories (
                    id TEXT PRIMARY KEY,
                    category TEXT NOT NULL DEFAULT 'preference',
                    content TEXT NOT NULL,
                    tags_json TEXT NOT NULL DEFAULT '[]',
                    importance INTEGER NOT NULL DEFAULT 3,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS usage_logs (
                    id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    model TEXT,
                    tokens_est INTEGER NOT NULL DEFAULT 0,
                    meta_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS settings_kv (
                    key TEXT PRIMARY KEY,
                    value_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )

    # --- Conversations & Messages ---
    def create_conversation(self, title: str, model: str, system_prompt: str) -> Dict[str, Any]:
        cid = str(uuid.uuid4())
        now = _utc_now()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO conversations (id, title, model, system_prompt, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (cid, title, model, system_prompt, now, now),
            )
        return self.get_conversation(cid)  # type: ignore[return-value]

    def list_conversations(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT c.*, COUNT(m.id) AS message_count
                FROM conversations c
                LEFT JOIN messages m ON m.conversation_id = c.id
                GROUP BY c.id
                ORDER BY c.updated_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_conversation(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM conversations WHERE id = ?", (conversation_id,)).fetchone()
            if not row:
                return None
            msgs = conn.execute(
                "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
                (conversation_id,),
            ).fetchall()
        data = dict(row)
        data["messages"] = [dict(m) for m in msgs]
        return data

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        model: Optional[str] = None,
    ) -> Dict[str, Any]:
        mid = str(uuid.uuid4())
        now = _utc_now()
        tokens_est = max(1, len(content) // 4)
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO messages (id, conversation_id, role, content, model, tokens_est, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (mid, conversation_id, role, content, model, tokens_est, now),
            )
            conn.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (now, conversation_id))
        return {
            "id": mid,
            "conversation_id": conversation_id,
            "role": role,
            "content": content,
            "model": model,
            "tokens_est": tokens_est,
            "created_at": now,
        }

    def delete_conversation(self, conversation_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
            return cur.rowcount > 0

    # --- Long-Term Memories ---
    def create_memory(
        self,
        content: str,
        category: str = "preference",
        tags: Optional[List[str]] = None,
        importance: int = 3,
    ) -> Dict[str, Any]:
        mem_id = str(uuid.uuid4())
        now = _utc_now()
        tags_list = tags or []
        imp = max(1, min(5, int(importance)))
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO memories (id, category, content, tags_json, importance, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (mem_id, category, content, json.dumps(tags_list), imp, now, now),
            )
        return {
            "id": mem_id,
            "category": category,
            "content": content,
            "tags": tags_list,
            "importance": imp,
            "created_at": now,
            "updated_at": now,
        }

    def list_memories(self, query: str = "", category: str = "") -> List[Dict[str, Any]]:
        sql = "SELECT * FROM memories WHERE 1=1"
        params: List[Any] = []
        if query:
            sql += " AND (LOWER(content) LIKE ? OR LOWER(tags_json) LIKE ?)"
            pattern = f"%{query.lower()}%"
            params.extend([pattern, pattern])
        if category:
            sql += " AND category = ?"
            params.append(category)
        sql += " ORDER BY importance DESC, updated_at DESC"
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        results: List[Dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            d["tags"] = json.loads(d.pop("tags_json", "[]"))
            results.append(d)
        return results

    def update_memory(
        self,
        memory_id: str,
        content: Optional[str] = None,
        category: Optional[str] = None,
        tags: Optional[List[str]] = None,
        importance: Optional[int] = None,
    ) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM memories WHERE id = ?", (memory_id,)).fetchone()
            if not row:
                return None
            new_content = content if content is not None else row["content"]
            new_cat = category if category is not None else row["category"]
            new_tags = json.dumps(tags) if tags is not None else row["tags_json"]
            new_imp = max(1, min(5, int(importance))) if importance is not None else row["importance"]
            now = _utc_now()
            conn.execute(
                "UPDATE memories SET content=?, category=?, tags_json=?, importance=?, updated_at=? WHERE id=?",
                (new_content, new_cat, new_tags, new_imp, now, memory_id),
            )
        return {
            "id": memory_id,
            "category": new_cat,
            "content": new_content,
            "tags": json.loads(new_tags),
            "importance": new_imp,
            "created_at": row["created_at"],
            "updated_at": now,
        }

    def delete_memory(self, memory_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
            return cur.rowcount > 0

    # --- Usage Logs ---
    def log_usage(
        self,
        event_type: str,
        model: Optional[str] = None,
        tokens_est: int = 0,
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO usage_logs (id, event_type, model, tokens_est, meta_json, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), event_type, model, tokens_est, json.dumps(meta or {}), _utc_now()),
            )

    def get_usage_summary(self) -> Dict[str, Any]:
        with self._connect() as conn:
            totals = conn.execute(
                "SELECT COUNT(*) AS events, COALESCE(SUM(tokens_est), 0) AS total_tokens FROM usage_logs"
            ).fetchone()
            by_type = conn.execute(
                "SELECT event_type, COUNT(*) AS count, COALESCE(SUM(tokens_est), 0) AS tokens FROM usage_logs GROUP BY event_type"
            ).fetchall()
            convo_count = conn.execute("SELECT COUNT(*) AS c FROM conversations").fetchone()["c"]
            msg_count = conn.execute("SELECT COUNT(*) AS c FROM messages").fetchone()["c"]
            mem_count = conn.execute("SELECT COUNT(*) AS c FROM memories").fetchone()["c"]
        return {
            "total_events": totals["events"],
            "total_tokens_est": totals["total_tokens"],
            "conversations": convo_count,
            "messages": msg_count,
            "memories": mem_count,
            "breakdown": [dict(r) for r in by_type],
        }
