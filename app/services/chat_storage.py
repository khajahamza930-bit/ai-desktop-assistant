import sqlite3
import uuid

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


from app.core.paths import DEFAULT_DATABASE, prepare_database


class ChatStorage:
    def __init__(self, db_path=None):
        if db_path is None:
            prepare_database()
            self.db_path = DEFAULT_DATABASE
        else:
            self.db_path = Path(db_path)

        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def _connection(self):
        connection = sqlite3.connect(str(self.db_path), timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")

        try:
            with connection:
                yield connection
        finally:
            connection.close()

    @staticmethod
    def _timestamp():
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    def initialize(self):
        with self._connection() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL DEFAULT 'New Chat',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                    content TEXT NOT NULL CHECK(length(trim(content)) > 0),
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id)
                        REFERENCES conversations(id)
                        ON DELETE CASCADE
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_messages_conversation
                ON messages(conversation_id, id)
            """)

    def create_conversation(self, title="New Chat"):
        title = str(title).strip() or "New Chat"
        conversation_id = uuid.uuid4().hex
        timestamp = self._timestamp()

        with self._connection() as connection:
            connection.execute("""
                INSERT INTO conversations (id, title, created_at, updated_at)
                VALUES (?, ?, ?, ?)
            """, (conversation_id, title, timestamp, timestamp))

        return conversation_id

    def list_conversations(self):
        with self._connection() as connection:
            rows = connection.execute("""
                SELECT id, title, created_at, updated_at
                FROM conversations
                ORDER BY updated_at DESC, rowid DESC
            """).fetchall()

        return [dict(row) for row in rows]

    def add_message(self, conversation_id, role, content):
        if role not in ("user", "assistant"):
            raise ValueError("Role must be 'user' or 'assistant'.")

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Message content cannot be empty.")

        content = content.strip()
        timestamp = self._timestamp()

        with self._connection() as connection:
            connection.execute("""
                INSERT INTO messages (
                    conversation_id, role, content, created_at
                )
                VALUES (?, ?, ?, ?)
            """, (conversation_id, role, content, timestamp))

            if role == "user":
                row = connection.execute("""
                    SELECT title
                    FROM conversations
                    WHERE id = ?
                """, (conversation_id,)).fetchone()

                if row and row["title"] == "New Chat":
                    title = " ".join(content.split())

                    if len(title) > 40:
                        title = title[:37].rstrip() + "..."

                    connection.execute("""
                        UPDATE conversations
                        SET title = ?, updated_at = ?
                        WHERE id = ?
                    """, (title, timestamp, conversation_id))
                else:
                    connection.execute("""
                        UPDATE conversations
                        SET updated_at = ?                     WHERE id = ?
                    """, (timestamp, conversation_id))
            else:
                connection.execute("""
                    UPDATE conversations
                    SET updated_at = ?
                    WHERE id = ?
                """, (timestamp, conversation_id))

    def get_messages(self, conversation_id):
        with self._connection() as connection:
            rows = connection.execute("""
                SELECT id, conversation_id, role, content, created_at
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id ASC
            """, (conversation_id,)).fetchall()

        return [dict(row) for row in rows]

    def replace_last_assistant_message(self, conversation_id, content):
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Message content cannot be empty.")

        content = content.strip()
        timestamp = self._timestamp()

        with self._connection() as connection:
            row = connection.execute("""
                SELECT id
                FROM messages
                WHERE conversation_id = ? AND role = 'assistant'
                ORDER BY id DESC
                LIMIT 1
            """, (conversation_id,)).fetchone()

            if row is None:
                raise ValueError("Assistant message not found.")

            connection.execute("""
                UPDATE messages
                SET content = ?, created_at = ?
                WHERE id = ?
            """, (content, timestamp, row["id"]))

            connection.execute("""
                UPDATE conversations
                SET updated_at = ?
                WHERE id = ?
            """, (timestamp, conversation_id))

    def rename_conversation(self, conversation_id, title):
        clean_title = " ".join(str(title).split())
        if not clean_title:
            raise ValueError("Conversation title cannot be empty.")

        if len(clean_title) > 60:
            clean_title = clean_title[:57].rstrip() + "..."

        timestamp = self._timestamp()

        with self._connection() as connection:
            cursor = connection.execute("""
                UPDATE conversations
                SET title = ?, updated_at = ?
                WHERE id = ?
            """, (clean_title, timestamp, conversation_id))

            if cursor.rowcount == 0:
                raise ValueError("Conversation not found.")

    def delete_conversation(self, conversation_id):
        with self._connection() as connection:
            cursor = connection.execute("""
                DELETE FROM conversations
                WHERE id = ?
            """, (conversation_id,))

            if cursor.rowcount == 0:
                raise ValueError("Conversation not found.")