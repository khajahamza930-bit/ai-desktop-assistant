import sqlite3

from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path

from app.services.chat_storage import DEFAULT_DATABASE


class TaskService:
    MAX_TITLE_LENGTH = 120
    MAX_DESCRIPTION_LENGTH = 2000

    PRIORITIES = {"low", "medium", "high"}
    STATUSES = {"pending", "in_progress", "completed"}

    def __init__(self, db_path=None):
        self.db_path = Path(db_path) if db_path else DEFAULT_DATABASE
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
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

    @staticmethod
    def _validate_due_date(due_date):
        if due_date in (None, ""):
            return None

        if not isinstance(due_date, str):
            raise ValueError("Due date must be a YYYY-MM-DD string.")

        try:
            parsed = date.fromisoformat(due_date)
        except ValueError:
            raise ValueError("Due date must use YYYY-MM-DD format.") from None

        if parsed.isoformat() != due_date:
            raise ValueError("Due date must use YYYY-MM-DD format.")

        return due_date

    @classmethod
    def _validate(cls, title, description, due_date, priority, status):
        if not isinstance(title, str):
            raise ValueError("Task title must be text.")

        title = " ".join(title.split())

        if not title:
            raise ValueError("Task title cannot be empty.")

        if len(title) > cls.MAX_TITLE_LENGTH:
            raise ValueError(
                f"Task title cannot exceed {cls.MAX_TITLE_LENGTH} characters."
            )

        if not isinstance(description, str):
            raise ValueError("Task description must be text.")

        description = description.strip()

        if len(description) > cls.MAX_DESCRIPTION_LENGTH:
            raise ValueError(
                f"Task description cannot exceed "
                f"{cls.MAX_DESCRIPTION_LENGTH} characters."
            )

        if not isinstance(priority, str) or priority not in cls.PRIORITIES:
            raise ValueError("Priority must be low, medium, or high.")

        if not isinstance(status, str) or status not in cls.STATUSES:
            raise ValueError(
                "Status must be pending, in_progress, or completed."
            )

        return {
            "title": title,
            "description": description,
            "due_date": cls._validate_due_date(due_date),
            "priority": priority,
            "status": status,
        }

    def initialize(self):
        with self._connection() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL
                        CHECK(length(trim(title)) BETWEEN 1 AND 120),
                    description TEXT NOT NULL DEFAULT '',
                    due_date TEXT,
                    priority TEXT NOT NULL
                        CHECK(priority IN ('low', 'medium', 'high')),
                    status TEXT NOT NULL
                        CHECK(status IN ('pending', 'in_progress', 'completed')),
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_tasks_status_due_date
                ON tasks(status, due_date)
            """)

    def add_task(
        self,
        title,
        description="",
        due_date=None,
        priority="medium",
        status="pending",
    ):
        values = self._validate(
            title, description, due_date, priority, status
        )
        timestamp = self._timestamp()

        with self._connection() as connection:
            cursor = connection.execute("""
                INSERT INTO tasks (
                    title, description, due_date, priority, status,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                values["title"],
                values["description"],
                values["due_date"],
                values["priority"],
                values["status"],
                timestamp,
                timestamp,
            ))

            task_id = cursor.lastrowid

        return self.get_task(task_id)

    def get_task(self, task_id):
        with self._connection() as connection:
            row = connection.execute("""
                SELECT id, title, description, due_date, priority, status,
                       created_at, updated_at
                FROM tasks
                WHERE id = ?
            """, (task_id,)).fetchone()

        return dict(row) if row else None

    def list_tasks(self, status=None):
        if status is not None and status not in self.STATUSES:
            raise ValueError(
                "Status must be pending, in_progress, or completed."
            )

        with self._connection() as connection:
            if status is None:
                rows = connection.execute("""
                    SELECT id, title, description, due_date, priority, status,
                           created_at, updated_at
                    FROM tasks
                    ORDER BY
                        CASE WHEN due_date IS NULL THEN 1 ELSE 0 END,
                        due_date ASC,
                        created_at DESC,
                        id DESC
                """).fetchall()
            else:
                rows = connection.execute("""
                    SELECT id, title, description, due_date, priority, status,
                           created_at, updated_at
                    FROM tasks
                    WHERE status = ?
                    ORDER BY
                        CASE WHEN due_date IS NULL THEN 1 ELSE 0 END,
                        due_date ASC,
                        created_at DESC,
                        id DESC
                """, (status,)).fetchall()

        return [dict(row) for row in rows]

    def update_task(
        self,
        task_id,
        title,
        description="",
        due_date=None,
        priority="medium",
        status="pending",
    ):
        values = self._validate(
            title, description, due_date, priority, status
        )

        with self._connection() as connection:
            cursor = connection.execute("""
                UPDATE tasks
                SET title = ?,
                    description = ?,
                    due_date = ?,
                    priority = ?,
                    status = ?,
                    updated_at = ?
                WHERE id = ?
            """, (
                values["title"],
                values["description"],
                values["due_date"],
                values["priority"],
                values["status"],
                self._timestamp(),
                task_id,
            ))

            if cursor.rowcount == 0:
                raise ValueError("Task not found.")

        return self.get_task(task_id)

    def delete_task(self, task_id):
        with self._connection() as connection:
            cursor = connection.execute("""
                DELETE FROM tasks
                WHERE id = ?
            """, (task_id,))

            if cursor.rowcount == 0:
                raise ValueError("Task not found.")