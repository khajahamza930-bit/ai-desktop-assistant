import sqlite3

from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path

from app.core.paths import DEFAULT_DATABASE, prepare_database


_UNSET = object()


class TaskService:
    MAX_TITLE_LENGTH = 120
    MAX_DESCRIPTION_LENGTH = 2000

    PRIORITIES = {"low", "medium", "high"}
    STATUSES = {"pending", "in_progress", "completed"}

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

        try:
            with connection:
                yield connection
        finally:
            connection.close()

    @staticmethod
    def _timestamp():
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    @staticmethod
    def _normalize_datetime(value, field_name):
        if isinstance(value, datetime):
            parsed = value
        elif isinstance(value, str):
            try:
                parsed = datetime.fromisoformat(
                    value.replace("Z", "+00:00")
                )
            except ValueError:
                raise ValueError(
                    f"{field_name} must be an ISO 8601 datetime with timezone."
                ) from None
        else:
            raise ValueError(
                f"{field_name} must be an ISO 8601 datetime with timezone."
            )

        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError(
                f"{field_name} must include a timezone."
            )

        return parsed.astimezone(timezone.utc).isoformat(timespec="seconds")

    @classmethod
    def _validate_reminder_at(cls, reminder_at):
        if reminder_at in (None, ""):
            return None

        return cls._normalize_datetime(reminder_at, "Reminder time")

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
    def _validate(
        cls, title, description, due_date, priority, status, reminder_at
    ):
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
            "reminder_at": cls._validate_reminder_at(reminder_at),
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
                    updated_at TEXT NOT NULL,
                    reminder_at TEXT,
                    reminder_notified_at TEXT
                )
            """)

            # Safely upgrade databases created before reminders existed.
            columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(tasks)"
                ).fetchall()
            }

            if "reminder_at" not in columns:
                connection.execute(
                    "ALTER TABLE tasks ADD COLUMN reminder_at TEXT"
                )

            if "reminder_notified_at" not in columns:
                connection.execute(
                    "ALTER TABLE tasks ADD COLUMN reminder_notified_at TEXT"
                )

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_tasks_status_due_date
                ON tasks(status, due_date)
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_tasks_reminders
                ON tasks(status, reminder_at, reminder_notified_at)
            """)

    def add_task(
        self,
        title,
        description="",
        due_date=None,
        priority="medium",
        status="pending",
        reminder_at=None,
    ):
        values = self._validate(
            title, description, due_date, priority, status, reminder_at
        )
        timestamp = self._timestamp()

        with self._connection() as connection:
            cursor = connection.execute("""
                INSERT INTO tasks (
                    title, description, due_date, priority, status,
                    created_at, updated_at, reminder_at, reminder_notified_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL)
            """, (
                values["title"],
                values["description"],
                values["due_date"],
                values["priority"],
                values["status"],
                timestamp,
                timestamp,
                values["reminder_at"],
            ))

            task_id = cursor.lastrowid

        return self.get_task(task_id)

    def get_task(self, task_id):
        with self._connection() as connection:
            row = connection.execute("""
                SELECT *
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
                    SELECT *
                    FROM tasks
                    ORDER BY
                        CASE WHEN due_date IS NULL THEN 1 ELSE 0 END,
                        due_date ASC,
                        created_at DESC,
                        id DESC
                """).fetchall()
            else:
                rows = connection.execute("""
                    SELECT *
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
        title=None,
        description=None,
        due_date=_UNSET,
        priority=None,
        status=None,
        reminder_at=_UNSET,
    ):
        with self._connection() as connection:
            existing = connection.execute(
                "SELECT * FROM tasks WHERE id = ?",
                (task_id,),
            ).fetchone()

            if existing is None:
                raise ValueError("Task not found.")

            values = self._validate(
                existing["title"] if title is None else title,
                existing["description"] if description is None else description,
                existing["due_date"] if due_date is _UNSET else due_date,
                existing["priority"] if priority is None else priority,
                existing["status"] if status is None else status,
                existing["reminder_at"] if reminder_at is _UNSET else reminder_at,
            )

            connection.execute("""
                UPDATE tasks
                SET title = ?,
                    description = ?,
                    due_date = ?,
                    priority = ?,
                    status = ?,
                    reminder_notified_at = CASE
                        WHEN reminder_at IS NOT ? THEN NULL
                        ELSE reminder_notified_at
                    END,
                    reminder_at = ?,
                    updated_at = ?
                WHERE id = ?
            """, (
                values["title"],
                values["description"],
                values["due_date"],
                values["priority"],
                values["status"],
                values["reminder_at"],
                values["reminder_at"],
                self._timestamp(),
                task_id,
            ))

        return self.get_task(task_id)

    def claim_due_reminders(self, now=None):
        """Atomically claim due reminders so they are delivered only once."""
        current_time = (
            self._normalize_datetime(now, "Current time")
            if now is not None
            else self._timestamp()
        )

        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            rows = connection.execute("""
                SELECT *
                FROM tasks
                WHERE reminder_at IS NOT NULL
                  AND reminder_at <= ?
                  AND reminder_notified_at IS NULL
                  AND status != 'completed'
                ORDER BY reminder_at ASC, id ASC
            """, (current_time,)).fetchall()

            reminders = [dict(row) for row in rows]

            for reminder in reminders:
                connection.execute("""
                    UPDATE tasks
                    SET reminder_notified_at = ?
                    WHERE id = ?
                      AND reminder_notified_at IS NULL
                """, (current_time, reminder["id"]))

                reminder["reminder_notified_at"] = current_time

        return reminders

    def delete_task(self, task_id):
        with self._connection() as connection:
            cursor = connection.execute("""
                DELETE FROM tasks
                WHERE id = ?
            """, (task_id,))

            if cursor.rowcount == 0:
                raise ValueError("Task not found.")
