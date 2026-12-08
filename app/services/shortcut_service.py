import sqlite3
import uuid

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from app.services.application_service import ApplicationService


from app.core.paths import DEFAULT_DATABASE, prepare_database


class ShortcutService:
    MAX_NAME_LENGTH = 32
    MAX_PROMPT_LENGTH = 4000

    def __init__(self, db_path=None):
        if db_path is None:
            prepare_database()
            self.db_path = DEFAULT_DATABASE
        else:
            self.db_path = Path(db_path)

        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.application_ids = set(ApplicationService.APPLICATIONS)
        self.initialize()

    @contextmanager
    def _connection(self):
        connection = sqlite3.connect(str(self.db_path), timeout=10)
        connection.row_factory = sqlite3.Row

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
                CREATE TABLE IF NOT EXISTS shortcuts (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    action_type TEXT NOT NULL
                        CHECK(action_type IN ('application', 'ai')),
                    target TEXT,
                    prompt TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    CHECK (
                        (action_type = 'application'
                            AND target IS NOT NULL
                            AND prompt IS NULL)
                        OR
                        (action_type = 'ai'
                            AND target IS NULL
                            AND prompt IS NOT NULL)
                    )
                )
            """)

    def _validate(self, name, action_type, target, prompt):
        if not isinstance(name, str):
            raise ValueError("Shortcut name must be text.")

        name = name.strip()

        if not name or len(name) > self.MAX_NAME_LENGTH:
            raise ValueError(
                f"Shortcut name must contain 1 to "
                f"{self.MAX_NAME_LENGTH} characters."
            )

        if action_type == "application":
            if target not in self.application_ids:
                raise ValueError("This application is not allowed.")

            return {
                "name": name,
                "action_type": "application",
                "target": target,
                "prompt": None,
            }

        if action_type == "ai":
            if not isinstance(prompt, str) or not prompt.strip():
                raise ValueError("AI shortcut prompt cannot be empty.")

            prompt = prompt.strip()

            if len(prompt) > self.MAX_PROMPT_LENGTH:
                raise ValueError("AI shortcut prompt is too long.")

            return {
                "name": name,
                "action_type": "ai",
                "target": None,
                "prompt": prompt,
            }

        raise ValueError("Unsupported shortcut type.")

    def list_shortcuts(self):
        with self._connection() as connection:
            rows = connection.execute("""
                SELECT id, name, action_type, target, prompt,
                       created_at, updated_at
                FROM shortcuts
                ORDER BY name COLLATE NOCASE ASC
            """).fetchall()

        return [dict(row) for row in rows]

    def add_shortcut(
        self, name, action_type, target=None, prompt=None
    ):
        values = self._validate(name, action_type, target, prompt)
        shortcut_id = uuid.uuid4().hex
        timestamp = self._timestamp()

        try:
            with self._connection() as connection:
                connection.execute("""
                    INSERT INTO shortcuts (
                        id, name, action_type, target, prompt,
                        created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    shortcut_id,
                    values["name"],
                    values["action_type"],
                    values["target"],
                    values["prompt"],
                    timestamp,
                    timestamp,
                ))
        except sqlite3.IntegrityError as error:
            raise ValueError(
                "A shortcut with this name already exists."
            ) from error

        return shortcut_id

    def update_shortcut(
        self, shortcut_id, name, action_type,
        target=None, prompt=None
    ):
        if not isinstance(shortcut_id, str) or not shortcut_id.strip():
            raise ValueError("Invalid shortcut ID.")

        values = self._validate(name, action_type, target, prompt)

        try:
            with self._connection() as connection:
                cursor = connection.execute("""
                    UPDATE shortcuts
                    SET name = ?, action_type = ?, target = ?,
                        prompt = ?, updated_at = ?
                    WHERE id = ?
                """, (
                    values["name"],
                    values["action_type"],
                    values["target"],
                    values["prompt"],
                    self._timestamp(),
                    shortcut_id,
                ))

                if cursor.rowcount == 0:
                    raise ValueError("Shortcut was not found.")
        except sqlite3.IntegrityError as error:
            raise ValueError(
                "A shortcut with this name already exists."
            ) from error

    def delete_shortcut(self, shortcut_id):
        if not isinstance(shortcut_id, str) or not shortcut_id.strip():
            raise ValueError("Invalid shortcut ID.")

        with self._connection() as connection:
            cursor = connection.execute(
                "DELETE FROM shortcuts WHERE id = ?",
                (shortcut_id,),
            )

            if cursor.rowcount == 0:
                raise ValueError("Shortcut was not found.")