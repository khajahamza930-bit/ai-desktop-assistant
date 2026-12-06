from PySide6.QtCore import QThread, Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)


class _SystemMonitorThread(QThread):
    snapshot_ready = Signal(dict)
    info_ready = Signal(dict)

    def __init__(self, service, parent=None):
        super().__init__(parent)
        self.service = service

    def run(self):
        try:
            self.info_ready.emit(self.service.get_system_info())
        except Exception:
            self.info_ready.emit({})

        while not self.isInterruptionRequested():
            try:
                self.snapshot_ready.emit(self.service.get_snapshot())
            except Exception:
                self.snapshot_ready.emit({})

            self.msleep(3000)


class SystemPage(QWidget):
    def __init__(self, system_service, application_service, parent=None):
        super().__init__(parent)
        self.system_service = system_service
        self.application_service = application_service
        self.metric_widgets = {}
        self.info_values = {}
        self.application_buttons = {}
        self.status_label = None

        self._build_ui()
        self._build_application_buttons()
        self._build_system_buttons()

        self.monitor = _SystemMonitorThread(self.system_service, self)
        self.monitor.snapshot_ready.connect(self._update_snapshot)
        self.monitor.info_ready.connect(self._update_system_info)
        self.monitor.start()

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 22, 28, 24)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(18)

        heading = QLabel("System Control Center")
        heading.setObjectName("InfoCardTitle")
        layout.addWidget(heading)

        subtitle = QLabel(
            "Monitor your hardware, inspect device information, "
            "and open Windows tools."
        )
        subtitle.setObjectName("InfoCardSubtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        metrics_grid = QGridLayout()
        metrics_grid.setSpacing(12)

        for index, (key, title) in enumerate([
            ("cpu", "PROCESSOR"),
            ("memory", "MEMORY"),
            ("gpu", "GRAPHICS"),
            ("battery", "BATTERY"),
        ]):
            card, value, detail, progress = self._create_metric_card(title)
            self.metric_widgets[key] = {
                "value": value,
                "detail": detail,
                "progress": progress,
            }
            metrics_grid.addWidget(card, index // 2, index % 2)

        layout.addLayout(metrics_grid)

        info_card = self._create_section("DEVICE INFORMATION")
        info_grid = QGridLayout()
        info_grid.setHorizontalSpacing(24)
        info_grid.setVerticalSpacing(12)

        for index, (key, title) in enumerate([
            ("device_name", "Device"),
            ("operating_system", "Operating system"),
            ("processor", "Processor"),
            ("architecture", "Architecture"),
            ("gpu_name", "Graphics"),
            ("total_memory_bytes", "Installed memory"),
        ]):
            title_label = QLabel(title)
            title_label.setObjectName("MutedText")
            value_label = QLabel("Loading...")
            value_label.setWordWrap(True)
            self.info_values[key] = value_label

            cell = QVBoxLayout()
            cell.addWidget(title_label)
            cell.addWidget(value_label)
            info_grid.addLayout(cell, index // 2, index % 2)

        info_card.layout().addLayout(info_grid)
        layout.addWidget(info_card)

        app_card = self._create_section("APPLICATION LAUNCHER")
        self.application_grid = QGridLayout()
        self.application_grid.setSpacing(10)
        app_card.layout().addLayout(self.application_grid)
        layout.addWidget(app_card)

        tools_card = self._create_section("WINDOWS SYSTEM TOOLS")
        self.tools_grid = QGridLayout()
        self.tools_grid.setSpacing(10)
        tools_card.layout().addLayout(self.tools_grid)
        layout.addWidget(tools_card)

        self.status_label = QLabel("Starting system monitor...")
        self.status_label.setObjectName("MutedText")
        layout.addWidget(self.status_label)
        layout.addStretch(1)

        scroll.setWidget(content)
        outer.addWidget(scroll)

    @staticmethod
    def _create_section(title):
        card = QFrame()
        card.setObjectName("InfoCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 16, 18, 18)
        layout.setSpacing(12)

        heading = QLabel(title)
        heading.setObjectName("SectionLabel")
        layout.addWidget(heading)
        return card

    @staticmethod
    def _create_metric_card(title):
        card = QFrame()
        card.setObjectName("InfoCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(8)

        heading = QLabel(title)
        heading.setObjectName("SectionLabel")

        value = QLabel("Measuring...")
        value.setObjectName("InfoCardTitle")

        detail = QLabel("Waiting for system data")
        detail.setObjectName("InfoCardSubtitle")
        detail.setWordWrap(True)

        progress = QProgressBar()
        progress.setRange(0, 100)
        progress.setValue(0)
        progress.setTextVisible(False)
        progress.setFixedHeight(7)

        layout.addWidget(heading)
        layout.addWidget(value)
        layout.addWidget(detail)
        layout.addWidget(progress)

        return card, value, detail, progress

    def _build_application_buttons(self):
        applications = self.application_service.APPLICATIONS

        for index, (app_id, details) in enumerate(applications.items()):
            name = details.get("name", app_id.title())
            available = details.get("path")
            available = bool(available and available.is_file())

            button = QPushButton(name if available else name + " (Unavailable)")
            button.setObjectName("SecondaryButton")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setEnabled(available)
            button.clicked.connect(
                lambda checked=False, selected=app_id:
                self._launch_application(selected)
            )

            self.application_buttons[app_id] = button
            self.application_grid.addWidget(button, index // 3, index % 3)

    def _build_system_buttons(self):
        tools = [
            ("settings", "Windows Settings"),
            ("task_manager", "Task Manager"),
            ("control_panel", "Control Panel"),
            ("resource_monitor", "Resource Monitor"),
            ("device_manager", "Device Manager"),
        ]

        for index, (tool_id, title) in enumerate(tools):
            button = QPushButton(title)
            button.setObjectName("SecondaryButton")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(
                lambda checked=False, selected=tool_id:
                self._open_system_tool(selected)
            )
            self.tools_grid.addWidget(button, index // 3, index % 3)

    def _launch_application(self, app_id):
        result = self.application_service.launch(app_id)
        self._show_action_result(result)

    def _open_system_tool(self, tool_id):
        result = self.system_service.open_system_tool(tool_id)
        self._show_action_result(result)

    def _show_action_result(self, result):
        message = result.get("message", "The requested action could not be completed.")
        self.status_label.setText(message)

    @staticmethod
    def _format_bytes(value):
        if value is None:
            return "Unavailable"

        size = float(value)
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if size < 1024 or unit == "TB":
                return f"{size:.1f} {unit}"
            size /= 1024

        return "Unavailable"

    def _set_metric(self, key, value, detail, percentage=None):
        widgets = self.metric_widgets[key]
        widgets["value"].setText(value)
        widgets["detail"].setText(detail)

        progress = widgets["progress"]
        if percentage is None:
            progress.setValue(0)
            progress.setFormat("")
        else:
            progress.setValue(max(0, min(100, int(percentage))))
            progress.setFormat("")

    def _update_snapshot(self, snapshot):
        cpu = snapshot.get("cpu_percent")
        if cpu is None:
            self._set_metric("cpu", "Measuring...", "Collecting CPU samples")
        else:
            self._set_metric(
                "cpu",
                f"{cpu:.1f}%",
                "Current processor utilization",
                cpu,
            )

        memory = snapshot.get("memory")
        if memory:
            self._set_metric(
                "memory",
                f'{memory["usage_percent"]:.1f}%',
                f'{self._format_bytes(memory["used_bytes"])} used of '
                f'{self._format_bytes(memory["total_bytes"])}',
                memory["usage_percent"],
            )
        else:
            self._set_metric("memory", "Unavailable", "Memory data unavailable")

        gpu = snapshot.get("gpu") or {}
        if gpu.get("available"):
            gpu_usage = gpu.get("utilization_percent")
            gpu_memory = (
                f'{gpu.get("memory_used_mb", 0):.0f} MB / '
                f'{gpu.get("memory_total_mb", 0):.0f} MB video memory'
            )
            self._set_metric(
                "gpu",
                f"{gpu_usage:.1f}%" if gpu_usage is not None else "Available",
                gpu_memory,
                gpu_usage,
            )
        else:
            self._set_metric("gpu", "Unavailable", "NVIDIA monitoring utility not detected")

        battery = snapshot.get("battery")
        if battery and battery.get("available"):
            percentage = battery.get("percentage")
            state = "Charging" if battery.get("charging") else (
                "Connected to AC" if battery.get("on_ac_power") else "On battery"
            )
            self._set_metric(
                "battery",
                f"{percentage}%",
                state,
                percentage,
            )
        elif battery:
            self._set_metric("battery", "No battery", "AC power or battery not detected")
        else:
            self._set_metric("battery", "Unavailable", "Power information unavailable")

        self.status_label.setText("Live monitoring · Refreshes every 3 seconds")

    def _update_system_info(self, info):
        if not info:
            for label in self.info_values.values():
                label.setText("Unavailable")
            return

        values = {
            "device_name": info.get("device_name", "Unknown"),
            "operating_system": (
                f'{info.get("operating_system", "Windows")} '
                f'{info.get("release", "")} · {info.get("os_version", "")}'
            ),
            "processor": info.get("processor", "Unknown"),
            "architecture": info.get("architecture", "Unknown"),
            "gpu_name": info.get("gpu_name", "Not detected"),
            "total_memory_bytes": self._format_bytes(
                info.get("total_memory_bytes")
            ),
        }

        for key, value in values.items():
            self.info_values[key].setText(str(value))

    def stop_monitoring(self):
        if self.monitor.isRunning():
            self.monitor.requestInterruption()
            self.monitor.wait(7000)