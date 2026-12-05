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


if __name__ == "__main__":
    unittest.main()