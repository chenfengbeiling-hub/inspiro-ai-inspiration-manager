"""
Inspiro - Database Models
==========================
SQLite-based data layer for inspirations, topics, and settings.
No ORM dependency - uses Python's built-in sqlite3.
"""

import sqlite3
import json
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "inspiro.db")


def get_connection() -> sqlite3.Connection:
    """Get a database connection with row factory."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    """Initialize database tables."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inspirations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            title TEXT DEFAULT '',
            category TEXT DEFAULT '其他',
            tags TEXT DEFAULT '[]',
            keywords TEXT DEFAULT '[]',
            confidence REAL DEFAULT 0.0,
            status TEXT DEFAULT 'active',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            category TEXT DEFAULT '综合',
            source_inspirations TEXT DEFAULT '[]',
            score REAL DEFAULT 0.0,
            status TEXT DEFAULT 'new',
            created_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)

    # Insert default settings
    defaults = {
        "auto_push_enabled": "true",
        "auto_push_interval_hours": "6",
        "topics_per_push": "3",
        "notification_enabled": "true",
        "min_inspirations_for_topic": "2",
    }
    for key, value in defaults.items():
        cursor.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
            (key, value),
        )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Inspiration CRUD
# ---------------------------------------------------------------------------

def add_inspiration(content: str, title: str = "", category: str = "其他",
                    tags: List[str] = None, keywords: List[str] = None,
                    confidence: float = 0.0) -> int:
    """Add a new inspiration. Returns the new ID."""
    now = datetime.now().isoformat()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO inspirations
           (content, title, category, tags, keywords, confidence, status, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, 'active', ?, ?)""",
        (
            content,
            title,
            category,
            json.dumps(tags or [], ensure_ascii=False),
            json.dumps(keywords or [], ensure_ascii=False),
            confidence,
            now,
            now,
        ),
    )
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return new_id


def get_inspiration(inspiration_id: int) -> Optional[Dict]:
    """Get a single inspiration by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM inspirations WHERE id = ?", (inspiration_id,))
    row = cursor.fetchone()
    conn.close()
    if row is None:
        return None
    return _row_to_inspiration(row)


def get_inspirations(category: str = None, status: str = "active",
                     search: str = None, limit: int = 100,
                     offset: int = 0) -> List[Dict]:
    """Get inspirations with optional filters."""
    query = "SELECT * FROM inspirations WHERE 1=1"
    params = []

    if status:
        query += " AND status = ?"
        params.append(status)
    if category and category != "全部":
        query += " AND category = ?"
        params.append(category)
    if search:
        query += " AND (content LIKE ? OR title LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [_row_to_inspiration(row) for row in rows]


def update_inspiration(inspiration_id: int, **kwargs) -> bool:
    """Update an inspiration's fields."""
    allowed_fields = {"content", "title", "category", "tags", "keywords",
                      "confidence", "status"}
    updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
    if not updates:
        return False

    updates["updated_at"] = datetime.now().isoformat()

    set_clause = ", ".join([f"{k} = ?" for k in updates])
    values = list(updates.values()) + [inspiration_id]

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        f"UPDATE inspirations SET {set_clause} WHERE id = ?", values
    )
    conn.commit()
    conn.close()
    return cursor.rowcount > 0


def delete_inspiration(inspiration_id: int) -> bool:
    """Delete an inspiration."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM inspirations WHERE id = ?", (inspiration_id,))
    conn.commit()
    conn.close()
    return cursor.rowcount > 0


def count_inspirations(status: str = "active", category: str = None) -> int:
    """Count inspirations."""
    query = "SELECT COUNT(*) FROM inspirations WHERE status = ?"
    params = [status]
    if category and category != "全部":
        query += " AND category = ?"
        params.append(category)

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(query, params)
    count = cursor.fetchone()[0]
    conn.close()
    return count


def get_category_stats() -> List[Dict]:
    """Get inspiration counts by category."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """SELECT category, COUNT(*) as count
           FROM inspirations
           WHERE status = 'active'
           GROUP BY category
           ORDER BY count DESC"""
    )
    rows = cursor.fetchall()
    conn.close()
    return [{"category": row["category"], "count": row["count"]} for row in rows]


def _row_to_inspiration(row: sqlite3.Row) -> Dict:
    """Convert a database row to a dictionary."""
    return {
        "id": row["id"],
        "content": row["content"],
        "title": row["title"],
        "category": row["category"],
        "tags": json.loads(row["tags"]),
        "keywords": json.loads(row["keywords"]),
        "confidence": row["confidence"],
        "status": row["status"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


# ---------------------------------------------------------------------------
# Topic CRUD
# ---------------------------------------------------------------------------

def add_topic(title: str, description: str = "", category: str = "综合",
              source_inspirations: List[int] = None, score: float = 0.0) -> int:
    """Add a new topic suggestion. Returns the new ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO topics (title, description, category, source_inspirations, score, status, created_at)
           VALUES (?, ?, ?, ?, ?, 'new', ?)""",
        (
            title,
            description,
            category,
            json.dumps(source_inspirations or []),
            score,
            datetime.now().isoformat(),
        ),
    )
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return new_id


def get_topics(status: str = None, limit: int = 50, offset: int = 0) -> List[Dict]:
    """Get topics with optional status filter."""
    query = "SELECT * FROM topics"
    params = []
    if status:
        query += " WHERE status = ?"
        params.append(status)
    query += " ORDER BY score DESC, created_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [_row_to_topic(row) for row in rows]


def update_topic_status(topic_id: int, status: str) -> bool:
    """Update a topic's status (new/approved/rejected/used)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE topics SET status = ? WHERE id = ?", (status, topic_id)
    )
    conn.commit()
    conn.close()
    return cursor.rowcount > 0


def delete_topic(topic_id: int) -> bool:
    """Delete a topic."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM topics WHERE id = ?", (topic_id,))
    conn.commit()
    conn.close()
    return cursor.rowcount > 0


def count_topics(status: str = None) -> int:
    """Count topics."""
    conn = get_connection()
    cursor = conn.cursor()
    if status:
        cursor.execute("SELECT COUNT(*) FROM topics WHERE status = ?", (status,))
    else:
        cursor.execute("SELECT COUNT(*) FROM topics")
    count = cursor.fetchone()[0]
    conn.close()
    return count


def _row_to_topic(row: sqlite3.Row) -> Dict:
    """Convert a topic row to a dictionary."""
    return {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"],
        "category": row["category"],
        "source_inspirations": json.loads(row["source_inspirations"]),
        "score": row["score"],
        "status": row["status"],
        "created_at": row["created_at"],
    }


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

def get_setting(key: str, default: str = "") -> str:
    """Get a setting value."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = cursor.fetchone()
    conn.close()
    return row["value"] if row else default


def set_setting(key: str, value: str):
    """Set a setting value."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
        (key, value),
    )
    conn.commit()
    conn.close()


def get_all_settings() -> Dict[str, str]:
    """Get all settings."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM settings")
    rows = cursor.fetchall()
    conn.close()
    return {row["key"]: row["value"] for row in rows}
