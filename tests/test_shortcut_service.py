import tempfile
import unittest
from pathlib import Path

from app.services.shortcut_service import ShortcutService


class ShortcutServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_jarvis.db"
        self.service = ShortcutService(self.db_path)
        self.application_id = next(iter(self.service.application_ids))

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_create_and_list_ai_shortcut(self):
        shortcut_id = self.service.add_shortcut(
            name="Explain Code",
            action_type="ai",
            prompt="Explain this code step by step.",
        )

        shortcuts = self.service.list_shortcuts()

        self.assertEqual(len(shortcuts), 1)
        self.assertEqual(shortcuts[0]["id"], shortcut_id)
        self.assertEqual(shortcuts[0]["name"], "Explain Code")
        self.assertEqual(shortcuts[0]["action_type"], "ai")
        self.assertEqual(
            shortcuts[0]["prompt"],
            "Explain this code step by step.",
        )

    def test_create_application_shortcut(self):
        shortcut_id = self.service.add_shortcut(
            name="Open My App",
            action_type="application",
            target=self.application_id,
        )

        shortcut = self.service.list_shortcuts()[0]

        self.assertEqual(shortcut["id"], shortcut_id)
        self.assertEqual(shortcut["target"], self.application_id)
        self.assertIsNone(shortcut["prompt"])

    def test_update_shortcut(self):
        shortcut_id = self.service.add_shortcut(
            name="Old Name",
            action_type="ai",
            prompt="Old prompt",
        )

        self.service.update_shortcut(
            shortcut_id,
            name="New Name",
            action_type="ai",
            prompt="Updated prompt",
        )

        shortcut = self.service.list_shortcuts()[0]

        self.assertEqual(shortcut["name"], "New Name")
        self.assertEqual(shortcut["prompt"], "Updated prompt")

    def test_delete_shortcut(self):
        shortcut_id = self.service.add_shortcut(
            name="Temporary",
            action_type="ai",
            prompt="Temporary prompt",
        )

        self.service.delete_shortcut(shortcut_id)

        self.assertEqual(self.service.list_shortcuts(), [])

    def test_duplicate_names_are_rejected_case_insensitively(self):
        self.service.add_shortcut(
            name="My Shortcut",
            action_type="ai",
            prompt="First prompt",
        )

        with self.assertRaisesRegex(ValueError, "already exists"):
            self.service.add_shortcut(
                name="my shortcut",
                action_type="ai",
                prompt="Second prompt",
            )

    def test_invalid_application_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "not allowed"):
            self.service.add_shortcut(
                name="Invalid App",
                action_type="application",
                target="unknown_application",
            )

    def test_empty_ai_prompt_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "cannot be empty"):
            self.service.add_shortcut(
                name="Empty Prompt",
                action_type="ai",
                prompt="   ",
            )

    def test_shortcut_persists_after_reopening_database(self):
        self.service.add_shortcut(
            name="Persistent Shortcut",
            action_type="ai",
            prompt="Remember this prompt.",
        )

        reopened_service = ShortcutService(self.db_path)
        shortcuts = reopened_service.list_shortcuts()

        self.assertEqual(len(shortcuts), 1)
        self.assertEqual(
            shortcuts[0]["name"],
            "Persistent Shortcut",
        )

    def test_missing_shortcut_cannot_be_deleted(self):
        with self.assertRaisesRegex(ValueError, "not found"):
            self.service.delete_shortcut("missing-id")


if __name__ == "__main__":
    unittest.main()