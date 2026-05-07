import json
import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "emails.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS emails (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            provider TEXT NOT NULL,
            provider_email_id TEXT NOT NULL,
            thread_id TEXT,
            sender TEXT,
            recipient TEXT,
            subject TEXT,
            snippet TEXT,
            body TEXT,
            date TEXT,
            priority TEXT,
            model_priority TEXT,
            context TEXT,
            is_read INTEGER DEFAULT 0,
            user_label TEXT,
            UNIQUE(provider, provider_email_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            provider TEXT NOT NULL,
            provider_email_id TEXT NOT NULL,
            text TEXT NOT NULL,
            label TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
        """
    )

    conn.commit()
    conn.close()


def migrate_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("PRAGMA table_info(emails)")
    columns = [row["name"] for row in cur.fetchall()]

    migrations = {
        "thread_id": "ALTER TABLE emails ADD COLUMN thread_id TEXT",
        "recipient": "ALTER TABLE emails ADD COLUMN recipient TEXT",
        "user_label": "ALTER TABLE emails ADD COLUMN user_label TEXT",
        "model_priority": "ALTER TABLE emails ADD COLUMN model_priority TEXT",
    }

    for column, sql in migrations.items():
        if column not in columns:
            cur.execute(sql)

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            provider TEXT NOT NULL,
            provider_email_id TEXT NOT NULL,
            text TEXT NOT NULL,
            label TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
        """
    )

    conn.commit()
    conn.close()


def save_email(email: dict):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        INSERT OR REPLACE INTO emails (
            provider,
            provider_email_id,
            thread_id,
            sender,
            recipient,
            subject,
            snippet,
            body,
            date,
            priority,
            model_priority,
            context,
            is_read,
            user_label
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, COALESCE(
            (SELECT user_label FROM emails WHERE provider = ? AND provider_email_id = ?),
            NULL
        ))
        """,
        (
            email.get("provider", ""),
            email.get("id", ""),
            email.get("thread_id", ""),
            email.get("from", ""),
            email.get("to", ""),
            email.get("subject", ""),
            email.get("snippet", ""),
            email.get("body", ""),
            email.get("date", ""),
            email.get("priority", "media"),
            email.get("model_priority", "media"),
            ",".join(email.get("context", [])),
            1 if email.get("is_read") else 0,
            email.get("provider", ""),
            email.get("id", ""),
        ),
    )

    conn.commit()
    conn.close()


def get_saved_emails(priority="todas", context="todos"):
    conn = get_connection()
    cur = conn.cursor()

    query = "SELECT * FROM emails WHERE 1=1"
    params = []

    if priority and priority != "todas":
        query += " AND priority = ?"
        params.append(priority)

    if context and context != "todos":
        query += " AND context LIKE ?"
        params.append(f"%{context}%")

    query += " ORDER BY id DESC LIMIT 300"

    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()

    emails = []

    for row in rows:
        context_value = row["context"] or ""

        emails.append(
            {
                "provider": row["provider"],
                "id": row["provider_email_id"],
                "thread_id": row["thread_id"],
                "from": row["sender"],
                "to": row["recipient"],
                "subject": row["subject"],
                "snippet": row["snippet"],
                "body": row["body"],
                "date": row["date"],
                "priority": row["priority"],
                "model_priority": row["model_priority"],
                "context": context_value.split(",") if context_value else [],
                "is_read": bool(row["is_read"]),
                "user_label": row["user_label"],
            }
        )

    return emails


def get_email_by_provider_id(provider: str, provider_email_id: str):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT * FROM emails
        WHERE provider = ? AND provider_email_id = ?
        """,
        (provider, provider_email_id),
    )

    row = cur.fetchone()
    conn.close()

    if not row:
        return None

    return {
        "provider": row["provider"],
        "id": row["provider_email_id"],
        "thread_id": row["thread_id"],
        "from": row["sender"],
        "to": row["recipient"],
        "subject": row["subject"],
        "snippet": row["snippet"],
        "body": row["body"],
        "date": row["date"],
        "priority": row["priority"],
        "model_priority": row["model_priority"],
        "context": row["context"],
        "is_read": bool(row["is_read"]),
        "user_label": row["user_label"],
    }


def add_feedback(provider: str, provider_email_id: str, text: str, label: str):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        INSERT INTO feedback (
            provider,
            provider_email_id,
            text,
            label
        )
        VALUES (?, ?, ?, ?)
        """,
        (provider, provider_email_id, text, label),
    )

    cur.execute(
        """
        UPDATE emails
        SET priority = ?, user_label = ?
        WHERE provider = ? AND provider_email_id = ?
        """,
        (label, label, provider, provider_email_id),
    )

    conn.commit()
    conn.close()


def get_training_rows():
    conn = get_connection()
    cur = conn.cursor()

    rows = []

    cur.execute("SELECT text, label FROM feedback")

    for row in cur.fetchall():
        rows.append(
            {
                "text": row["text"],
                "label": row["label"],
            }
        )

    conn.close()
    return rows


def save_setting(key: str, value):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        INSERT OR REPLACE INTO settings (key, value)
        VALUES (?, ?)
        """,
        (key, json.dumps(value, ensure_ascii=False)),
    )

    conn.commit()
    conn.close()


def get_setting(key: str, default=None):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = cur.fetchone()

    conn.close()

    if not row:
        return default

    try:
        return json.loads(row["value"])
    except Exception:
        return default


def get_all_settings():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT key, value FROM settings")
    rows = cur.fetchall()

    conn.close()

    settings = {}

    for row in rows:
        try:
            settings[row["key"]] = json.loads(row["value"])
        except Exception:
            settings[row["key"]] = row["value"]

    return settings


def save_many_settings(settings: dict):
    for key, value in settings.items():
        save_setting(key, value)