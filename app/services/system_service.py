import csv
import ctypes
import os
import platform
import shutil
import subprocess
from ctypes import wintypes
from pathlib import Path


class _FILETIME(ctypes.Structure):
    _fields_ = [
        ("dwLowDateTime", wintypes.DWORD),
        ("dwHighDateTime", wintypes.DWORD),
    ]


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD),
        ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


class _SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [
        ("ACLineStatus", wintypes.BYTE),
        ("BatteryFlag", wintypes.BYTE),
        ("BatteryLifePercent", wintypes.BYTE),
        ("SystemStatusFlag", wintypes.BYTE),
        ("BatteryLifeTime", wintypes.DWORD),
        ("BatteryFullLifeTime", wintypes.DWORD),
    ]


class SystemService:
    SYSTEM_TOOLS = {
        "settings": ["explorer.exe", "ms-settings:"],
        "task_manager": ["taskmgr.exe"],
        "control_panel": ["control.exe"],
        "resource_monitor": ["resmon.exe"],
        "device_manager": ["mmc.exe", "devmgmt.msc"],
    }

    def __init__(
        self,
        process_factory=subprocess.Popen,
        command_runner=subprocess.run,
    ):
        self._process_factory = process_factory
        self._command_runner = command_runner
        self._previous_cpu_times = None

    @staticmethod
    def _filetime_value(value):
        return (value.dwHighDateTime << 32) | value.dwLowDateTime

    @staticmethod
    def _calculate_cpu_percent(previous, current):
        if previous is None:
            return None

        previous_idle, previous_total = previous
        current_idle, current_total = current

        total_delta = current_total - previous_total
        idle_delta = current_idle - previous_idle

        if total_delta <= 0:
            return None

        usage = (total_delta - idle_delta) / total_delta * 100
        return round(max(0.0, min(100.0, usage)), 1)

    def _read_cpu_percent(self):
        if os.name != "nt":
            return None

        idle = _FILETIME()
        kernel = _FILETIME()
        user = _FILETIME()

        try:
            success = ctypes.windll.kernel32.GetSystemTimes(
                ctypes.byref(idle),
                ctypes.byref(kernel),
                ctypes.byref(user),
            )
        except (AttributeError, OSError):
            return None

        if not success:
            return None

        idle_value = self._filetime_value(idle)
        kernel_value = self._filetime_value(kernel)
        user_value = self._filetime_value(user)

        current = (
            idle_value,
            kernel_value + user_value,
        )

        result = self._calculate_cpu_percent(
            self._previous_cpu_times,
            current,
        )
        self._previous_cpu_times = current
        return result

    @staticmethod
    def _read_memory():
        if os.name != "nt":
            return None

        status = _MEMORYSTATUSEX()
        status.dwLength = ctypes.sizeof(status)

        try:
            success = ctypes.windll.kernel32.GlobalMemoryStatusEx(
                ctypes.byref(status)
            )
        except (AttributeError, OSError):
            return None

        if not success or status.ullTotalPhys <= 0:
            return None

        total = status.ullTotalPhys
        available = status.ullAvailPhys
        used = total - available

        return {
            "total_bytes": total,
            "used_bytes": used,
            "available_bytes": available,
            "usage_percent": round(used / total * 100, 1),
        }

    @staticmethod
    def _read_battery():
        if os.name != "nt":
            return None

        status = _SYSTEM_POWER_STATUS()

        try:
            success = ctypes.windll.kernel32.GetSystemPowerStatus(
                ctypes.byref(status)
            )
        except (AttributeError, OSError):
            return None

        if not success:
            return None

        if status.BatteryFlag == 128 or status.BatteryLifePercent == 255:
            return {
                "available": False,
                "percentage": None,
                "charging": False,
                "on_ac_power": status.ACLineStatus == 1,
            }

        return {
            "available": True,
            "percentage": int(status.BatteryLifePercent),
            "charging": bool(status.BatteryFlag & 8),
            "on_ac_power": status.ACLineStatus == 1,
        }

    def _find_nvidia_smi(self):
        executable = shutil.which("nvidia-smi")
        if executable:
            return executable

        candidates = [
            Path(os.environ.get("ProgramFiles", "C:\\Program Files"))
            / "NVIDIA Corporation"
            / "NVSMI"
            / "nvidia-smi.exe",
            Path(os.environ.get("SystemRoot", "C:\\Windows"))
            / "System32"
            / "nvidia-smi.exe",
        ]

        for candidate in candidates:
            if candidate.is_file():
                return str(candidate)

        return None

    def _read_gpu(self):
        executable = self._find_nvidia_smi()
        if not executable:
            return {
                "available": False,
                "name": None,
                "utilization_percent": None,
                "memory_used_mb": None,
                "memory_total_mb": None,
            }

        command = [
            executable,
            "--query-gpu=name,utilization.gpu,memory.used,memory.total",
            "--format=csv,noheader,nounits",
        ]

        try:
            result = self._command_runner(
                command,
                capture_output=True,
                text=True,
                timeout=3,
                check=True,
            )
            row = next(csv.reader([result.stdout.strip()]))
            if len(row) != 4:
                raise ValueError("Unexpected NVIDIA GPU output")

            return {
                "available": True,
                "name": row[0].strip(),
                "utilization_percent": float(row[1].strip()),
                "memory_used_mb": float(row[2].strip()),
                "memory_total_mb": float(row[3].strip()),
            }
        except (
            OSError,
            subprocess.SubprocessError,
            ValueError,
            StopIteration,
        ):
            return {
                "available": False,
                "name": None,
                "utilization_percent": None,
                "memory_used_mb": None,
                "memory_total_mb": None,
            }

    def get_snapshot(self):
        return {
            "cpu_percent": self._read_cpu_percent(),
            "memory": self._read_memory(),
            "gpu": self._read_gpu(),
            "battery": self._read_battery(),
        }

    def get_system_info(self):
        memory = self._read_memory()
        gpu = self._read_gpu()

        try:
            from app.services.application_service import ApplicationService

            applications = [
                {
                    "id": app_id,
                    "name": details["name"],
                    "available": details["path"].is_file(),
                }
                for app_id, details in ApplicationService.APPLICATIONS.items()
            ]
        except (ImportError, KeyError, OSError):
            applications = []

        return {
            "device_name": platform.node() or "Unknown",
            "operating_system": platform.system(),
            "os_version": platform.version(),
            "release": platform.release(),
            "architecture": platform.machine(),
            "processor": (
                platform.processor()
                or os.environ.get("PROCESSOR_IDENTIFIER", "Unknown")
            ),
            "total_memory_bytes": (
                memory["total_bytes"] if memory else None
            ),
            "gpu_name": gpu["name"] or "Not detected",
            "applications": applications,
        }

    def open_system_tool(self, tool_id):
        if not isinstance(tool_id, str):
            return {
                "success": False,
                "error": "unknown_tool",
                "message": "Unknown system tool.",
            }

        command = self.SYSTEM_TOOLS.get(tool_id)
        if command is None:
            return {
                "success": False,
                "error": "unknown_tool",
                "message": "This system action is not allowed.",
            }

        if os.name != "nt":
            return {
                "success": False,
                "error": "unsupported_platform",
                "message": "Windows system tools are only available on Windows.",
            }

        try:
            self._process_factory(command, shell=False)
        except OSError:
            return {
                "success": False,
                "error": "launch_failed",
                "message": "Could not open the requested Windows tool.",
            }

        return {
            "success": True,
            "error": None,
            "tool": tool_id,
            "message": f"Opening {tool_id.replace('_', ' ')}.",
        }