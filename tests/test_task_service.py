import tempfile
import unittest

from pathlib import Path

from app.services.task_service import TaskService


class TaskServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_jarvis.db"
        self.service = TaskService(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_create_and_get_task(self):
        task = self.service.add_task(
            "  Finish Python assignment  ",
            "Complete inheritance questions.",
            "2026-12-10",
            "high",
        )

        self.assertEqual(task["title"], "Finish Python assignment")
        self.assertEqual(task["description"], "Complete inheritance questions.")
        self.assertEqual(task["due_date"], "2026-12-10")
        self.assertEqual(task["priority"], "high")
        self.assertEqual(task["status"], "pending")
        self.assertEqual(self.service.get_task(task["id"])["id"], task["id"])

    def test_default_task_values(self):
        task = self.service.add_task("Read documentation")

        self.assertEqual(task["priority"], "medium")
        self.assertEqual(task["status"], "pending")
        self.assertIsNone(task["due_date"])

    def test_update_task(self):
        task = self.service.add_task("Old title")

        updated = self.service.update_task(
            task["id"],
            "New title",
            "Updated description",
            "2026-12-15",
            "high",
            "in_progress",
        )

        self.assertEqual(updated["title"], "New title")
        self.assertEqual(updated["description"], "Updated description")
        self.assertEqual(updated["due_date"], "2026-12-15")
        self.assertEqual(updated["priority"], "high")
        self.assertEqual(updated["status"], "in_progress")

    def test_delete_task(self):
        task = self.service.add_task("Temporary task")

        self.service.delete_task(task["id"])

        self.assertIsNone(self.service.get_task(task["id"]))

    def test_missing_task_cannot_be_updated_or_deleted(self):
        with self.assertRaisesRegex(ValueError, "Task not found"):
            self.service.update_task(999, "Missing task")

        with self.assertRaisesRegex(ValueError, "Task not found"):
            self.service.delete_task(999)

    def test_empty_title_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "cannot be empty"):
            self.service.add_task("   ")

    def test_invalid_priority_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Priority"):
            self.service.add_task("Test task", priority="urgent")

    def test_invalid_status_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Status"):
            self.service.add_task("Test task", status="started")

    def test_invalid_due_date_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            self.service.add_task("Test task", due_date="10/12/2026")

    def test_status_filter(self):
        self.service.add_task("First task", status="pending")
        self.service.add_task("Second task", status="completed")
        self.service.add_task("Third task", status="in_progress")

        completed = self.service.list_tasks(status="completed")

        self.assertEqual(len(completed), 1)
        self.assertEqual(completed[0]["title"], "Second task")

    def test_invalid_status_filter_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Status"):
            self.service.list_tasks(status="unknown")

    def test_tasks_persist_after_reopening_database(self):
        task = self.service.add_task("Persistent task")

        reopened_service = TaskService(self.db_path)
        restored = reopened_service.get_task(task["id"])

        self.assertIsNotNone(restored)
        self.assertEqual(restored["title"], "Persistent task")


    def test_create_task_with_reminder(self):
        task = self.service.add_task(
            "Study machine learning",
            reminder_at="2026-12-06T10:30:00+05:30",
        )

        self.assertEqual(
            task["reminder_at"],
            "2026-12-06T05:00:00+00:00",
        )
        self.assertIsNone(task["reminder_notified_at"])

    def test_reminder_requires_timezone(self):
        with self.assertRaisesRegex(ValueError, "timezone"):
            self.service.add_task(
                "Invalid reminder",
                reminder_at="2026-12-06T10:30:00",
            )

    def test_invalid_reminder_datetime_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "ISO 8601"):
            self.service.add_task(
                "Invalid reminder",
                reminder_at="tomorrow morning",
            )

    def test_claim_due_reminders_only_returns_due_unnotified_tasks(self):
        self.service.add_task(
            "Due reminder",
            reminder_at="2026-12-06T05:00:00+00:00",
        )
        self.service.add_task(
            "Future reminder",
            reminder_at="2026-12-06T12:00:00+00:00",
        )
        self.service.add_task(
            "No reminder",
        )

        reminders = self.service.claim_due_reminders(
            now="2026-12-06T06:00:00+00:00"
        )

        self.assertEqual(len(reminders), 1)
        self.assertEqual(reminders[0]["title"], "Due reminder")
        self.assertIsNotNone(reminders[0]["reminder_notified_at"])

    def test_claiming_same_reminder_twice_does_not_duplicate_it(self):
        task = self.service.add_task(
            "One-time reminder",
            reminder_at="2026-12-06T05:00:00+00:00",
        )

        first = self.service.claim_due_reminders(
            now="2026-12-06T06:00:00+00:00"
        )
        second = self.service.claim_due_reminders(
            now="2026-12-06T06:01:00+00:00"
        )

        self.assertEqual(len(first), 1)
        self.assertEqual(first[0]["id"], task["id"])
        self.assertEqual(second, [])

    def test_completed_tasks_are_not_claimed(self):
        self.service.add_task(
            "Completed task",
            status="completed",
            reminder_at="2026-12-06T05:00:00+00:00",
        )

        reminders = self.service.claim_due_reminders(
            now="2026-12-06T06:00:00+00:00"
        )

        self.assertEqual(reminders, [])

    def test_rescheduling_reminder_resets_notification_history(self):
        task = self.service.add_task(
            "Rescheduled task",
            reminder_at="2026-12-06T05:00:00+00:00",
        )
        self.service.claim_due_reminders(
            now="2026-12-06T06:00:00+00:00"
        )

        updated = self.service.update_task(
            task["id"],
            "Rescheduled task",
            reminder_at="2026-12-06T08:00:00+00:00",
        )

        self.assertEqual(
            updated["reminder_at"],
            "2026-12-06T08:00:00+00:00",
        )
        self.assertIsNone(updated["reminder_notified_at"])

    def test_unchanged_reminder_preserves_notification_history(self):
        task = self.service.add_task(
            "Unchanged reminder",
            reminder_at="2026-12-06T05:00:00+00:00",
        )
        self.service.claim_due_reminders(
            now="2026-12-06T06:00:00+00:00"
        )

        updated = self.service.update_task(
            task["id"],
            "Updated title",
            reminder_at="2026-12-06T05:00:00+00:00",
        )

        self.assertIsNotNone(updated["reminder_notified_at"])

    def test_reminders_persist_after_reopening_database(self):
        task = self.service.add_task(
            "Persistent reminder",
            reminder_at="2026-12-06T05:00:00+00:00",
        )

        reopened_service = TaskService(self.db_path)
        restored = reopened_service.get_task(task["id"])

        self.assertEqual(
            restored["reminder_at"],
            "2026-12-06T05:00:00+00:00",
        )
        self.assertIsNone(restored["reminder_notified_at"])

    def test_old_database_is_migrated_without_losing_tasks(self):
        with tempfile.TemporaryDirectory() as directory:
            old_db = Path(directory) / "old_tasks.db"

            import sqlite3
            connection = sqlite3.connect(str(old_db))
            connection.execute("""
                CREATE TABLE tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    due_date TEXT,
                    priority TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            connection.execute("""
                INSERT INTO tasks (
                    title, description, priority, status,
                    created_at, updated_at
                )
                VALUES ('Existing task', '', 'medium', 'pending', 'now', 'now')
            """)
            connection.commit()
            connection.close()

            migrated = TaskService(old_db)
            task = migrated.get_task(1)

            self.assertEqual(task["title"], "Existing task")
            self.assertIsNone(task["reminder_at"])
            self.assertIsNone(task["reminder_notified_at"])


if __name__ == "__main__":
    unittest.main()