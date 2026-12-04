import unittest

from app.services.command_service import CommandService


class CommandServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = CommandService()

    def assert_application(self, command, expected):
        result = self.service.parse(command)
        self.assertIsNotNone(result, command)
        self.assertEqual(result["intent"], "open_application")
        self.assertEqual(result["application"], expected)

    def test_existing_explicit_commands(self):
        self.assert_application("open notepad", "notepad")
        self.assert_application("launch calculator", "calculator")
        self.assert_application("start VS Code", "vscode")
        self.assert_application("open file explorer", "explorer")

    def test_conversational_explicit_commands(self):
        self.assert_application("I need to open calculator", "calculator")
        self.assert_application("Jarvis, please open my code editor", "vscode")

    def test_hinglish_commands(self):
        self.assert_application("notepad kholo", "notepad")
        self.assert_application("calculator chalao", "calculator")

    def test_natural_language_intents(self):
        self.assert_application(
            "I need to do some calculations", "calculator"
        )
        self.assert_application("Let's write something", "notepad")
        self.assert_application("Find my files", "explorer")
        self.assert_application("I want to work on code", "vscode")

    def test_ambiguous_or_unsafe_commands_are_rejected(self):
        self.assertIsNone(self.service.parse(""))
        self.assertIsNone(self.service.parse(None))
        self.assertIsNone(self.service.parse("hello Jarvis"))
        self.assertIsNone(self.service.parse("close the current task"))
        self.assertIsNone(self.service.parse("I don't want to write something"))
        self.assertIsNone(self.service.parse("I do not want to calculate"))
        self.assertIsNone(self.service.parse("never browse the internet"))
        self.assertIsNone(self.service.parse("open calculator and notepad"))

    def test_unknown_application_is_rejected(self):
        self.assertIsNone(self.service.parse("open Photoshop"))


if __name__ == "__main__":
    unittest.main()