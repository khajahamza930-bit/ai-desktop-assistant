import unittest
from unittest.mock import Mock

from app.services.system_service import SystemService


class SystemServiceTests(unittest.TestCase):
    def setUp(self):
        self.process_factory = Mock()
        self.command_runner = Mock()
        self.service = SystemService(
            process_factory=self.process_factory,
            command_runner=self.command_runner,
        )

    def test_cpu_usage_first_sample_is_unavailable(self):
        self.assertIsNone(
            self.service._calculate_cpu_percent(
                None,
                (100, 200),
            )
        )

    def test_cpu_usage_is_calculated_from_time_deltas(self):
        result = self.service._calculate_cpu_percent(
            (100, 200),
            (120, 300),
        )
        self.assertEqual(result, 80.0)

    def test_cpu_usage_is_bounded(self):
        result = self.service._calculate_cpu_percent(
            (100, 200),
            (300, 200),
        )
        self.assertIsNone(result)

    def test_snapshot_contains_all_monitoring_sections(self):
        self.service._read_cpu_percent = Mock(return_value=25.0)
        self.service._read_memory = Mock(return_value={"usage_percent": 50})
        self.service._read_gpu = Mock(return_value={"available": False})
        self.service._read_battery = Mock(return_value=None)

        snapshot = self.service.get_snapshot()

        self.assertEqual(snapshot["cpu_percent"], 25.0)
        self.assertEqual(snapshot["memory"]["usage_percent"], 50)
        self.assertFalse(snapshot["gpu"]["available"])
        self.assertIsNone(snapshot["battery"])

    def test_unknown_system_tool_is_rejected(self):
        result = self.service.open_system_tool("unknown")

        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "unknown_tool")
        self.process_factory.assert_not_called()

    def test_non_string_system_tool_is_rejected(self):
        result = self.service.open_system_tool(None)

        self.assertFalse(result["success"])
        self.process_factory.assert_not_called()

    def test_system_tool_commands_do_not_use_shell(self):
        self.assertIn("task_manager", SystemService.SYSTEM_TOOLS)
        self.assertEqual(
            SystemService.SYSTEM_TOOLS["task_manager"],
            ["taskmgr.exe"],
        )
        self.assertEqual(
            SystemService.SYSTEM_TOOLS["settings"],
            ["explorer.exe", "ms-settings:"],
        )


if __name__ == "__main__":
    unittest.main()