from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QApplication,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStyle,
    QSystemTrayIcon,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.core.config import GROQ_MODEL, get_api_key_source
from app.services.ai_worker import AIWorker
from app.services.credential_service import (
    delete_saved_api_key,
    save_api_key,
)
from app.services.application_service import ApplicationService
from app.services.chat_storage import ChatStorage
from app.services.command_service import CommandService
from app.services.shortcut_service import ShortcutService
from app.services.task_service import TaskService
from app.services.system_service import SystemService
from app.services.file_manager_service import FileManagerService
from app.ui.system_page import SystemPage
from app.ui.file_manager_page import FileManagerPage
from app.ui.shortcut_dialog import ShortcutManagerDialog
from app.ui.theme import APP_STYLE
from app.ui.widgets import (
    ChatInput,
    FlowLayout,
    MessageRow,
    SuggestionCard,
    ThinkingBubble,
)

APP_NAME = "NXT"

# (page name, small text under the title)
PAGES = [
    ("Chat", "Ask questions and give commands"),
    ("Tasks", "Notes, reminders and daily planning"),
    ("System", "Live system monitoring and controls"),
    ("Files", "Browse, search and open files"),
    ("Settings", "Environment status and configuration"),
]

SUGGESTIONS = [
    (
        "System",
        "Open VS Code",
        "Launch Visual Studio Code directly",
        "Open VS Code",
    ),
    (
        "Code",
        "Debug my code",
        "Walk through an error or snippet step by step",
        "Help debug my code",
    ),
    (
        "Writing",
        "Summarize notes",
        "Turn long paragraphs into clear bullet points",
        "Help me summarize a piece of text. Ask me to paste it.",
    ),
]


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(APP_NAME + " - AI Desktop Assistant")
        self.resize(1280, 820)
        self.setMinimumSize(940, 640)
        self.setStyleSheet(APP_STYLE)

        self.nav_buttons = {}
        self.welcome = None
        self.thinking_bubble = None
        self.latest_assistant_row = None
        self.regenerating = False
        self.chat_history = []
        self.chat_storage = ChatStorage()
        self.current_conversation_id = None
        self.ai_worker = None
        self.command_service = CommandService()
        self.application_service = ApplicationService()
        self.shortcut_service = ShortcutService(self.chat_storage.db_path)
        self.task_service = TaskService(self.chat_storage.db_path)
        self.system_service = SystemService()
        self.file_manager_service = FileManagerService(
            self.chat_storage.db_path
        )
        self.ai_request_succeeded = False
        self._closing = False
        self._quick_actions_expanded = True

        self._build_interface()
        self._connect_signals()
        self._restore_latest_conversation()
        self._set_status("AI engine: ready", state="ready", sidebar_text="Interface online")
        self._setup_reminder_notifications()
        QApplication.instance().aboutToQuit.connect(self.system_page.stop_monitoring)
        QApplication.instance().aboutToQuit.connect(self.file_manager_page.stop_search)

    # ---------- Building the interface ----------

    def _build_interface(self):
        root = QWidget()
        root.setObjectName("Root")
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.sidebar = self._build_sidebar()
        root_layout.addWidget(self.sidebar)

        workspace = QWidget()
        workspace.setObjectName("Workspace")
        workspace_layout = QVBoxLayout(workspace)
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(0)

        workspace_layout.addWidget(self._build_topbar())

        self.pages = QStackedWidget()
        self.pages.addWidget(self._build_chat_page())
        self.pages.addWidget(self._build_tasks_page())
        self.system_page = SystemPage(self.system_service, self.application_service)
        self.pages.addWidget(self.system_page)
        self.file_manager_page = FileManagerPage(self.file_manager_service)
        self.pages.addWidget(self.file_manager_page)
        self.pages.addWidget(self._build_settings_page())
        workspace_layout.addWidget(self.pages, 1)

        root_layout.addWidget(workspace, 1)
        self.setCentralWidget(root)

    def _build_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(256)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(16, 20, 16, 16)
        layout.setSpacing(8)

        # Logo and name
        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)

        logo = QLabel(APP_NAME[0])
        logo.setObjectName("Logo")
        logo.setFixedSize(36, 36)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)

        name_box = QVBoxLayout()
        name_box.setSpacing(0)

        brand = QLabel(APP_NAME)
        brand.setObjectName("Brand")
        subtitle = QLabel("Personal AI assistant")
        subtitle.setObjectName("BrandSubtitle")

        name_box.addWidget(brand)
        name_box.addWidget(subtitle)

        brand_row.addWidget(logo)
        brand_row.addLayout(name_box)
        brand_row.addStretch()
        layout.addLayout(brand_row)

        layout.addSpacing(14)

        self.new_chat_button = QPushButton("+  New chat")
        self.new_chat_button.setObjectName("PrimaryButton")
        self.new_chat_button.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self.new_chat_button)

        layout.addSpacing(14)

        menu_label = QLabel("MENU")
        menu_label.setObjectName("SectionLabel")
        layout.addWidget(menu_label)

        for name, _ in PAGES:
            button = QPushButton(name)
            button.setObjectName("NavButton")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            layout.addWidget(button)
            self.nav_buttons[name] = button

        layout.addSpacing(12)

        history_label = QLabel("CHAT HISTORY")
        history_label.setObjectName("SectionLabel")
        layout.addWidget(history_label)

        self.history_search = QLineEdit()
        self.history_search.setObjectName("HistorySearch")
        self.history_search.setPlaceholderText("Filter chats...")
        self.history_search.setClearButtonEnabled(True)
        layout.addWidget(self.history_search)

        self.history_list = QListWidget()
        self.history_list.setObjectName("HistoryList")
        self.history_list.setMinimumHeight(100)
        self.history_list.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.history_list.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        self.history_list.setToolTip(
            "Click to open · Right-click to rename or delete"
        )
        layout.addWidget(self.history_list, 1)

        # Status card at the bottom
        status_card = QFrame()
        status_card.setObjectName("StatusCard")
        status_layout = QHBoxLayout(status_card)
        status_layout.setContentsMargins(12, 10, 12, 10)
        status_layout.setSpacing(8)

        self.sidebar_status_dot = QLabel("\u25CF")
        self.sidebar_status_dot.setObjectName("StatusDot")
        self.sidebar_status_text = QLabel("Interface online")
        self.sidebar_status_text.setObjectName("StatusText")

        status_layout.addWidget(self.sidebar_status_dot)
        status_layout.addWidget(self.sidebar_status_text)
        status_layout.addStretch()
        layout.addWidget(status_card)

        return sidebar

    def _build_topbar(self):
        topbar = QFrame()
        topbar.setObjectName("TopBar")
        topbar.setFixedHeight(74)

        layout = QHBoxLayout(topbar)
        layout.setContentsMargins(24, 0, 28, 0)
        layout.setSpacing(14)

        self.sidebar_toggle_button = QPushButton("\u2630")
        self.sidebar_toggle_button.setObjectName("IconButton")
        self.sidebar_toggle_button.setFixedSize(36, 36)
        self.sidebar_toggle_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.sidebar_toggle_button.setToolTip("Toggle sidebar")
        layout.addWidget(self.sidebar_toggle_button)

        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        title_box.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        self.page_title = QLabel("Chat")
        self.page_title.setObjectName("PageTitle")
        self.page_subtitle = QLabel("")
        self.page_subtitle.setObjectName("PageSubtitle")

        title_box.addWidget(self.page_title)
        title_box.addWidget(self.page_subtitle)

        self.connection_status = QLabel("AI engine: ready")
        self.connection_status.setObjectName("StatusPill")
        self.connection_status.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addLayout(title_box)
        layout.addStretch()
        layout.addWidget(self.connection_status)

        return topbar

    def _build_chat_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 12, 40, 18)
        layout.setSpacing(10)

        self.chat_scroll = QScrollArea()
        self.chat_scroll.setWidgetResizable(True)
        self.chat_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.chat_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.messages_container = QWidget()
        self.messages_container.setObjectName("MessagesArea")
        self.messages_layout = QVBoxLayout(self.messages_container)
        self.messages_layout.setContentsMargins(8, 20, 12, 20)
        self.messages_layout.setSpacing(18)
        self.messages_layout.addStretch()

        self.chat_scroll.setWidget(self.messages_container)
        layout.addWidget(self.chat_scroll, 1)
        layout.addWidget(self._build_quick_actions())

        # Message box at the bottom
        self.composer = QFrame()
        self.composer.setObjectName("Composer")
        composer_layout = QHBoxLayout(self.composer)
        composer_layout.setContentsMargins(12, 9, 12, 9)
        composer_layout.setSpacing(10)
        composer_layout.setAlignment(Qt.AlignmentFlag.AlignBottom)

        self.message_input = ChatInput()
        self.message_input.setMinimumHeight(44)
        self.message_input.setPlaceholderText(
            "Ask something, run a command, or Shift+Enter for a new line..."
        )

        self.send_button = QPushButton("Send  \u21B5")
        self.send_button.setObjectName("PrimaryButton")
        self.send_button.setMinimumHeight(42)
        self.send_button.setCursor(Qt.CursorShape.PointingHandCursor)

        composer_layout.addWidget(self.message_input, 1)
        composer_layout.addWidget(self.send_button)
        layout.addWidget(self.composer)

        hint = QLabel(
            "Enter to send  \u00B7  Shift+Enter for new line  \u00B7  "
            "Right-click a chat in history to rename or delete"
        )
        hint.setObjectName("MutedText")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(hint)

        return page

    def _build_quick_actions(self):
        panel = QFrame()
        panel.setObjectName("QuickActionsPanel")

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(16, 11, 16, 12)
        layout.setSpacing(10)

        heading_row = QHBoxLayout()
        heading_row.setSpacing(10)

        heading = QLabel("QUICK ACTIONS")
        heading.setObjectName("QuickActionsHeading")

        self.quick_toggle_button = QPushButton("Hide \u25B4")
        self.quick_toggle_button.setObjectName("QuickToggleButton")
        self.quick_toggle_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.quick_toggle_button.setToolTip("Collapse or expand quick actions")

        self.manage_shortcuts_button = QPushButton("Manage")
        self.manage_shortcuts_button.setObjectName("QuickManageButton")
        self.manage_shortcuts_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        heading_row.addWidget(heading)
        heading_row.addStretch()
        heading_row.addWidget(self.quick_toggle_button)
        heading_row.addWidget(self.manage_shortcuts_button)
        layout.addLayout(heading_row)

        self.quick_actions_body = QWidget()
        body_layout = QVBoxLayout(self.quick_actions_body)
        body_layout.setContentsMargins(0, 4, 0, 0)
        body_layout.setSpacing(9)

        app_row = QHBoxLayout()
        app_row.setSpacing(10)

        app_label = QLabel("APPS")
        app_label.setObjectName("QuickActionsLabel")
        app_label.setFixedWidth(92)
        app_row.addWidget(app_label)

        app_flow_host = QWidget()
        app_flow = FlowLayout(app_flow_host, margin=0, h_spacing=8, v_spacing=8)
        applications = [
            ("Notepad", "notepad"),
            ("Calculator", "calculator"),
            ("VS Code", "vscode"),
            ("File Explorer", "explorer"),
        ]
        for name, app_id in applications:
            button = self._create_quick_button(name)
            button.clicked.connect(
                lambda checked=False, value=app_id:
                    self._run_application_shortcut(value)
            )
            app_flow.addWidget(button)
        app_row.addWidget(app_flow_host, 1)
        body_layout.addLayout(app_row)

        ai_row = QHBoxLayout()
        ai_row.setSpacing(10)

        ai_label = QLabel("AI TOOLS")
        ai_label.setObjectName("QuickActionsLabel")
        ai_label.setFixedWidth(92)
        ai_row.addWidget(ai_label)

        ai_flow_host = QWidget()
        ai_flow = FlowLayout(ai_flow_host, margin=0, h_spacing=8, v_spacing=8)
        ai_actions = [
            (
                "Explain",
                "Help me understand a programming concept step by step.",
            ),
            (
                "Summarize",
                "Help me summarize a piece of text. Ask me to paste it.",
            ),
            (
                "Translate",
                "Help me translate text. Ask me for the text and target language.",
            ),
            (
                "Improve Writing",
                "Help me improve a piece of writing. Ask me to paste it.",
            ),
        ]
        for name, prompt in ai_actions:
            button = self._create_quick_button(name)
            button.clicked.connect(
                lambda checked=False, value=prompt:
                    self._run_ai_shortcut(value)
            )
            ai_flow.addWidget(button)
        ai_row.addWidget(ai_flow_host, 1)
        body_layout.addLayout(ai_row)

        custom_row = QHBoxLayout()
        custom_row.setSpacing(10)

        custom_label = QLabel("MY SHORTCUTS")
        custom_label.setObjectName("QuickActionsLabel")
        custom_label.setFixedWidth(92)
        custom_row.addWidget(custom_label, 0, Qt.AlignmentFlag.AlignTop)

        self.custom_shortcuts_host = QWidget()
        self.custom_shortcuts_layout = FlowLayout(
            self.custom_shortcuts_host, margin=0, h_spacing=8, v_spacing=8
        )
        custom_row.addWidget(self.custom_shortcuts_host, 1)
        body_layout.addLayout(custom_row)

        layout.addWidget(self.quick_actions_body)

        self._refresh_custom_shortcuts()
        return panel

    @staticmethod
    def _create_quick_button(name):
        button = QPushButton(name)
        button.setObjectName("QuickActionButton")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        return button

    def _toggle_quick_actions(self):
        self._quick_actions_expanded = not self._quick_actions_expanded
        self.quick_actions_body.setVisible(self._quick_actions_expanded)
        self.quick_toggle_button.setText(
            "Hide \u25B4" if self._quick_actions_expanded else "Show \u25BE"
        )

    def _toggle_sidebar(self):
        self.sidebar.setVisible(not self.sidebar.isVisible())

    @staticmethod
    def _repolish(widget):
        style = widget.style()
        if style is not None:
            style.unpolish(widget)
            style.polish(widget)

    def _set_composer_focused(self, focused):
        self.composer.setProperty("focused", focused)
        self._repolish(self.composer)

    def _set_status(self, text, state="ready", sidebar_text=None):
        self.connection_status.setText(text)
        self.connection_status.setProperty("status", state)
        self._repolish(self.connection_status)

        self.sidebar_status_dot.setProperty("status", state)
        self._repolish(self.sidebar_status_dot)

        if sidebar_text is not None:
            self.sidebar_status_text.setText(sidebar_text)

    def _run_application_shortcut(self, application_id):
        result = self.application_service.launch(application_id)
        self._set_status(
            "Quick action: " + result["message"],
            state="ready" if result["success"] else "error",
        )

    def _run_ai_shortcut(self, prompt):
        if self.ai_worker is not None:
            return

        self.message_input.setText(prompt)
        self._send_message()

    def _run_custom_shortcut(self, shortcut_id):
        shortcut = next(
            (
                item
                for item in self.shortcut_service.list_shortcuts()
                if item["id"] == shortcut_id
            ),
            None,
        )

        if shortcut is None:
            self._set_status("Quick action: shortcut not found", state="error")
            self._refresh_custom_shortcuts()
            return

        if shortcut["action_type"] == "application":
            self._run_application_shortcut(shortcut["target"])
        else:
            self._run_ai_shortcut(shortcut["prompt"])

    def _refresh_custom_shortcuts(self):
        if not hasattr(self, "custom_shortcuts_layout"):
            return

        self.custom_shortcuts_layout.clear_widgets()
        shortcuts = self.shortcut_service.list_shortcuts()

        for shortcut in shortcuts:
            button = self._create_quick_button(shortcut["name"])
            button.setToolTip("Run " + shortcut["name"])
            button.clicked.connect(
                lambda checked=False, value=shortcut["id"]:
                    self._run_custom_shortcut(value)
            )
            self.custom_shortcuts_layout.addWidget(button)

        if not shortcuts:
            empty_label = QLabel("No custom shortcuts yet")
            empty_label.setObjectName("MutedText")
            self.custom_shortcuts_layout.addWidget(empty_label)

    def _open_shortcut_manager(self):
        dialog = ShortcutManagerDialog(
            self.shortcut_service,
            self,
        )
        dialog.exec()

        if dialog.shortcuts_changed:
            self._refresh_custom_shortcuts()
            self._set_status("Quick actions: shortcuts updated", state="ready")

    def _build_info_card(self, title, rows):
        card = QFrame()
        card.setObjectName("InfoCard")
        card.setMaximumWidth(620)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)

        heading = QLabel(title)
        heading.setObjectName("InfoCardTitle")
        layout.addWidget(heading)

        for label_text, value_text in rows:
            row = QHBoxLayout()
            label = QLabel(label_text)
            label.setObjectName("MutedText")
            value = QLabel(value_text)
            value.setObjectName("InfoCardSubtitle")
            value.setWordWrap(True)
            row.addWidget(label, 1)
            row.addWidget(value, 2)
            layout.addLayout(row)
        return card
    def _build_tasks_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 32, 40, 32)
        layout.setSpacing(18)

        header = QHBoxLayout()
        heading = QLabel("Tasks & Reminders")
        heading.setObjectName("InfoCardTitle")
        header.addWidget(heading)
        header.addStretch()

        add_button = QPushButton("+ Add Task")
        add_button.setObjectName("PrimaryButton")
        add_button.clicked.connect(self._open_task_editor)
        header.addWidget(add_button)
        layout.addLayout(header)

        stats_row = QHBoxLayout()
        stats_row.setSpacing(12)
        self.task_stat_labels = {}

        for key, label in (
            ("total", "Total"),
            ("pending", "Pending"),
            ("in_progress", "In Progress"),
            ("completed", "Completed"),
        ):
            stat_card = QFrame()
            stat_card.setObjectName("InfoCard")
            stat_layout = QVBoxLayout(stat_card)
            stat_layout.setContentsMargins(16, 12, 16, 12)

            value_label = QLabel("0")
            value_label.setObjectName("InfoCardTitle")
            caption = QLabel(label)
            caption.setObjectName("InfoCardSubtitle")

            stat_layout.addWidget(value_label)
            stat_layout.addWidget(caption)
            stats_row.addWidget(stat_card)
            self.task_stat_labels[key] = value_label

        layout.addLayout(stats_row)

        filter_row = QHBoxLayout()
        filter_label = QLabel("Show:")
        filter_label.setObjectName("MutedText")
        filter_row.addWidget(filter_label)

        self.task_filter = QComboBox()
        self.task_filter.addItem("All tasks", None)
        self.task_filter.addItem("Pending", "pending")
        self.task_filter.addItem("In Progress", "in_progress")
        self.task_filter.addItem("Completed", "completed")
        self.task_filter.currentIndexChanged.connect(
            lambda _index: self._refresh_tasks()
        )
        self.task_filter.setMaximumWidth(190)
        filter_row.addWidget(self.task_filter)
        filter_row.addStretch()
        layout.addLayout(filter_row)

        self.tasks_scroll = QScrollArea()
        self.tasks_scroll.setWidgetResizable(True)
        self.tasks_scroll.setFrameShape(QFrame.Shape.NoFrame)

        self.tasks_content = QWidget()
        self._tasks_layout = QVBoxLayout(self.tasks_content)
        self._tasks_layout.setContentsMargins(2, 2, 2, 2)
        self._tasks_layout.setSpacing(12)

        self.tasks_scroll.setWidget(self.tasks_content)
        layout.addWidget(self.tasks_scroll, 1)

        self._refresh_tasks()
        return page

    def _refresh_tasks(self):
        if not hasattr(self, "_tasks_layout"):
            return

        while self._tasks_layout.count():
            item = self._tasks_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        all_tasks = self.task_service.list_tasks()
        counts = {
            "total": len(all_tasks),
            "pending": sum(task["status"] == "pending" for task in all_tasks),
            "in_progress": sum(task["status"] == "in_progress" for task in all_tasks),
            "completed": sum(task["status"] == "completed" for task in all_tasks),
        }

        for key, value in counts.items():
            self.task_stat_labels[key].setText(str(value))

        selected_status = self.task_filter.currentData()
        visible_tasks = (
            self.task_service.list_tasks(status=selected_status)
            if selected_status
            else all_tasks
        )

        if not visible_tasks:
            empty_label = QLabel(
                "No tasks here yet. Select Add Task to create your first one."
                if not selected_status
                else "No tasks match this filter."
            )
            empty_label.setObjectName("MutedText")
            empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_label.setMinimumHeight(110)
            self._tasks_layout.addWidget(empty_label)

        for task in visible_tasks:
            self._tasks_layout.addWidget(self._create_task_card(task))

        self._tasks_layout.addStretch()

    def _create_task_card(self, task):
        card = QFrame()
        card.setObjectName("InfoCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 14, 18, 14)
        card_layout.setSpacing(9)

        top_row = QHBoxLayout()
        title = QLabel(task["title"])
        title.setObjectName("InfoCardTitle")
        title.setWordWrap(True)
        top_row.addWidget(title, 1)

        priority_label = QLabel(task["priority"].replace("_", " ").title())
        priority_label.setObjectName("MutedText")
        top_row.addWidget(priority_label)
        card_layout.addLayout(top_row)

        if task.get("description"):
            details = QLabel(task["description"])
            details.setObjectName("InfoCardSubtitle")
            details.setWordWrap(True)
            card_layout.addWidget(details)

        due_text = (
            f"Due: {task['due_date']}"
            if task.get("due_date")
            else "No due date"
        )
        due_label = QLabel(due_text)
        due_label.setObjectName("InfoCardSubtitle")
        card_layout.addWidget(due_label)

        actions = QHBoxLayout()
        status_combo = QComboBox()
        for label, value in (
            ("Pending", "pending"),
            ("In Progress", "in_progress"),
            ("Completed", "completed"),
        ):
            status_combo.addItem(label, value)

        current_index = status_combo.findData(task["status"])
        status_combo.setCurrentIndex(max(0, current_index))
        status_combo.currentIndexChanged.connect(
            lambda index, task_id=task["id"], combo=status_combo:
                self._update_task_status(task_id, combo.itemData(index))
        )
        status_combo.setMaximumWidth(160)
        actions.addWidget(status_combo)
        actions.addStretch()

        edit_button = QPushButton("Edit")
        edit_button.setObjectName("SecondaryButton")
        edit_button.clicked.connect(
            lambda _checked=False, current_task=task:
                self._open_task_editor(current_task)
        )
        actions.addWidget(edit_button)

        delete_button = QPushButton("Delete")
        delete_button.setObjectName("DangerButton")
        delete_button.clicked.connect(
            lambda _checked=False, task_id=task["id"]:
                self._delete_task(task_id)
        )
        actions.addWidget(delete_button)

        card_layout.addLayout(actions)
        return card

    def _setup_reminder_notifications(self):
        self.reminder_tray = None

        if QSystemTrayIcon.isSystemTrayAvailable():
            tray_icon = QApplication.style().standardIcon(
                QStyle.StandardPixmap.SP_ComputerIcon
            )
            self.reminder_tray = QSystemTrayIcon(tray_icon, self)
            self.reminder_tray.setToolTip("NXT task reminders")
            self.reminder_tray.show()

        self.reminder_timer = QTimer(self)
        self.reminder_timer.setInterval(30_000)
        self.reminder_timer.timeout.connect(self._check_due_reminders)
        self.reminder_timer.start()

        QTimer.singleShot(0, self._check_due_reminders)

    def _check_due_reminders(self):
        try:
            reminders = self.task_service.claim_due_reminders()
        except Exception as error:
            self.statusBar().showMessage(
                f"Reminder check failed: {error}",
                10000,
            )
            return

        for reminder in reminders:
            title = reminder["title"]
            description = reminder.get("description", "").strip()
            message = description or "You have a task waiting for you."

            if self.reminder_tray is not None:
                self.reminder_tray.showMessage(
                    "NXT reminder",
                    f"{title}\n{message}",
                    QSystemTrayIcon.MessageIcon.Information,
                    10000,
                )
            else:
                QMessageBox.information(
                    self,
                    "NXT reminder",
                    f"{title}\n\n{message}",
                )

    def _open_task_editor(self, task=None):
        from app.ui.task_dialog import TaskEditorDialog

        dialog = TaskEditorDialog(self, task)
        if not dialog.exec():
            return

        try:
            values = dialog.get_values()
            if task:
                self.task_service.update_task(task["id"], **values)
            else:
                self.task_service.add_task(**values)
            self._refresh_tasks()
        except (ValueError, TypeError) as error:
            QMessageBox.warning(self, "Task details", str(error))
        except Exception as error:
            QMessageBox.critical(
                self,
                "Task error",
                f"Could not save the task.\n\n{error}",
            )

    def _update_task_status(self, task_id, status):
        try:
            self.task_service.update_task(task_id, status=status)
            self._refresh_tasks()
        except Exception as error:
            QMessageBox.warning(
                self,
                "Task update",
                f"Could not update the task status.\n\n{error}",
            )
            self._refresh_tasks()

    def _delete_task(self, task_id):
        answer = QMessageBox.question(
            self,
            "Delete task",
            "Are you sure you want to delete this task?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            self.task_service.delete_task(task_id)
            self._refresh_tasks()
        except Exception as error:
            QMessageBox.critical(
                self,
                "Task error",
                f"Could not delete the task.\n\n{error}",
            )


    def _build_settings_page(self):
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(28, 24, 28, 24)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(18)

        heading = QLabel("NXT Configuration")
        heading.setObjectName("InfoCardTitle")
        layout.addWidget(heading)

        description = QLabel(
            "Review your AI connection and local application data."
        )
        description.setObjectName("InfoCardSubtitle")
        description.setWordWrap(True)
        layout.addWidget(description)

        ai_card = self._build_info_card(
            "AI ENGINE",
            [
                ("Provider", "Groq"),
                ("Model", GROQ_MODEL or "Not set"),
            ],
        )
        layout.addWidget(ai_card)

        api_section = QFrame()
        api_section.setObjectName("InfoCard")
        api_layout = QVBoxLayout(api_section)
        api_layout.setContentsMargins(18, 16, 18, 16)
        api_layout.setSpacing(10)

        api_heading = QLabel("GROQ API KEY")
        api_heading.setObjectName("InfoCardTitle")
        api_layout.addWidget(api_heading)

        api_description = QLabel(
            "Your key is stored securely in Windows Credential Manager. "
            "It is never displayed after saving."
        )
        api_description.setObjectName("InfoCardSubtitle")
        api_description.setWordWrap(True)
        api_layout.addWidget(api_description)

        self.api_key_input = QLineEdit()
        self.api_key_input.setObjectName("ApiKeyInput")
        self.api_key_input.setPlaceholderText("Paste your Groq API key")
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        api_layout.addWidget(self.api_key_input)

        self.api_key_status_label = QLabel()
        self.api_key_status_label.setObjectName("InfoCardSubtitle")
        self.api_key_status_label.setWordWrap(True)
        api_layout.addWidget(self.api_key_status_label)

        api_buttons = QHBoxLayout()

        save_api_key_button = QPushButton("Save API Key")
        save_api_key_button.setObjectName("PrimaryButton")
        save_api_key_button.setCursor(Qt.CursorShape.PointingHandCursor)
        save_api_key_button.clicked.connect(self._save_api_key)
        api_buttons.addWidget(save_api_key_button)

        remove_api_key_button = QPushButton("Remove Saved Key")
        remove_api_key_button.setObjectName("SecondaryButton")
        remove_api_key_button.setCursor(Qt.CursorShape.PointingHandCursor)
        remove_api_key_button.clicked.connect(self._remove_saved_api_key)
        api_buttons.addWidget(remove_api_key_button)

        api_buttons.addStretch(1)
        api_layout.addLayout(api_buttons)
        layout.addWidget(api_section)

        self._refresh_api_key_status()



        storage_card = self._build_info_card(
            "LOCAL STORAGE",
            [
                ("Chat History", "Enabled — SQLite"),
                ("Database", str(self.chat_storage.db_path)),
                ("Custom Shortcuts", "Stored in the local database"),
            ],
        )
        layout.addWidget(storage_card)

        actions_card = self._build_info_card(
            "APPLICATION",
            [
                ("Assistant", "NXT Desktop Assistant"),
                ("Interface", "Dark desktop interface"),
                ("Configuration", "Local environment settings"),
            ],
        )
        layout.addWidget(actions_card)

        copy_button = QPushButton("Copy Database Location")
        copy_button.setObjectName("SecondaryButton")
        copy_button.setCursor(Qt.CursorShape.PointingHandCursor)
        copy_button.clicked.connect(self._copy_database_path)
        layout.addWidget(copy_button, alignment=Qt.AlignmentFlag.AlignLeft)

        layout.addStretch(1)
        scroll.setWidget(content)
        page_layout.addWidget(scroll)
        return page

    def _refresh_api_key_status(self):
        source = get_api_key_source()

        if source == "Not configured":
            status = "Not configured. Add your Groq API key above."
        else:
            status = f"API key source: {source}"

        self.api_key_status_label.setText(status)

    def _save_api_key(self):
        api_key = self.api_key_input.text().strip()

        if not api_key:
            QMessageBox.warning(
                self,
                "Missing API key",
                "Enter your Groq API key first.",
            )
            return

        try:
            save_api_key(api_key)
            self.api_key_input.clear()
            self._refresh_api_key_status()
            QMessageBox.information(
                self,
                "API Key Saved",
                "Your Groq API key was saved securely in Windows Credential Manager.",
            )
        except Exception as error:
            QMessageBox.critical(
                self,
                "Could Not Save API Key",
                f"The API key could not be saved.\n\n{error}",
            )

    def _remove_saved_api_key(self):
        try:
            delete_saved_api_key()
            self.api_key_input.clear()
            self._refresh_api_key_status()
            QMessageBox.information(
                self,
                "Saved Key Removed",
                "The saved key was removed. If GROQ_API_KEY is configured "
                "in .env, NXT can still use that fallback.",
            )
        except Exception as error:
            QMessageBox.critical(
                self,
                "Could Not Remove API Key",
                f"The saved key could not be removed.\n\n{error}",
            )

    def _copy_database_path(self):
        QApplication.clipboard().setText(str(self.chat_storage.db_path))
        self.connection_status.setText("Database location copied")

    # ---------- Signals ----------

    def _connect_signals(self):
        self.sidebar_toggle_button.clicked.connect(self._toggle_sidebar)
        self.new_chat_button.clicked.connect(self._new_chat)
        self.send_button.clicked.connect(self._send_message)
        self.quick_toggle_button.clicked.connect(self._toggle_quick_actions)
        self.manage_shortcuts_button.clicked.connect(
            self._open_shortcut_manager
        )
        self.message_input.submit_requested.connect(self._send_message)
        self.message_input.focus_changed.connect(self._set_composer_focused)
        self.history_search.textChanged.connect(
            lambda _text: self._refresh_conversation_list()
        )
        self.history_list.itemClicked.connect(self._open_conversation_item)
        self.history_list.customContextMenuRequested.connect(
            self._open_history_context_menu
        )

        # i=index remembers the right page number for each button
        for index, (name, _) in enumerate(PAGES):
            self.nav_buttons[name].clicked.connect(
                lambda checked=False, i=index: self._navigate(i)
            )

        self._navigate(0)

    def _navigate(self, index):
        name, subtitle = PAGES[index]

        self.pages.setCurrentIndex(index)
        self.page_title.setText(name)
        self.page_subtitle.setText(subtitle)

        for i, (page_name, _) in enumerate(PAGES):
            self.nav_buttons[page_name].setChecked(i == index)

    def _refresh_conversation_list(self):
        conversations = self.chat_storage.list_conversations()
        query = self.history_search.text().strip().lower()

        self.history_list.blockSignals(True)
        self.history_list.clear()

        active_row = -1
        visible_index = 0

        for conversation in conversations:
            title = conversation["title"] or "New Chat"
            if query and query not in title.lower():
                continue

            item = QListWidgetItem(title)
            item.setData(
                Qt.ItemDataRole.UserRole,
                conversation["id"],
            )
            item.setToolTip(title)
            self.history_list.addItem(item)

            if conversation["id"] == self.current_conversation_id:
                active_row = visible_index
            visible_index += 1

        self.history_list.setCurrentRow(active_row)
        self.history_list.blockSignals(False)
        self.history_list.setEnabled(
            self.ai_worker is None
        )

    def _open_conversation_item(self, item):
        if self.ai_worker is not None:
            return

        conversation_id = item.data(Qt.ItemDataRole.UserRole)

        if not conversation_id:
            return

        if conversation_id == self.current_conversation_id:
            self._navigate(0)
            return

        self._load_conversation(conversation_id)
        self._navigate(0)

    def _open_history_context_menu(self, position):
        if self.ai_worker is not None:
            return

        item = self.history_list.itemAt(position)
        if item is None:
            return

        conversation_id = item.data(Qt.ItemDataRole.UserRole)
        if not conversation_id:
            return

        menu = QMenu(self)
        rename_action = menu.addAction("Rename")
        delete_action = menu.addAction("Delete")

        chosen = menu.exec(self.history_list.viewport().mapToGlobal(position))
        if chosen == rename_action:
            self._rename_conversation(conversation_id, item.text())
        elif chosen == delete_action:
            self._delete_conversation(conversation_id, item.text())

    def _rename_conversation(self, conversation_id, current_title):
        new_title, accepted = QInputDialog.getText(
            self,
            "Rename chat",
            "Conversation title:",
            text=current_title,
        )
        if not accepted:
            return

        try:
            self.chat_storage.rename_conversation(conversation_id, new_title)
        except ValueError as error:
            QMessageBox.warning(self, "Rename failed", str(error))
            return

        self._refresh_conversation_list()
        self._set_status("Chat renamed", state="ready")

    def _delete_conversation(self, conversation_id, title):
        answer = QMessageBox.question(
            self,
            "Delete chat",
            f'Delete "{title}" and all of its messages?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            self.chat_storage.delete_conversation(conversation_id)
        except ValueError as error:
            QMessageBox.warning(self, "Delete failed", str(error))
            return

        if conversation_id == self.current_conversation_id:
            self._restore_latest_conversation()
        else:
            self._refresh_conversation_list()

        self._set_status("Chat deleted", state="ready")

    # ---------- Chat ----------

    def _restore_latest_conversation(self):
        conversations = self.chat_storage.list_conversations()

        if conversations:
            self._load_conversation(conversations[0]["id"])
        else:
            self.current_conversation_id = (
                self.chat_storage.create_conversation()
            )
            self._clear_messages_area()
            self._show_welcome()
            self._refresh_conversation_list()

    def _clear_messages_area(self):
        self._remove_thinking_indicator()
        self.latest_assistant_row = None
        self.regenerating = False
        self.welcome = None

        while self.messages_layout.count() > 1:
            item = self.messages_layout.takeAt(0)
            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

    def _load_conversation(self, conversation_id):
        self.current_conversation_id = conversation_id
        self.chat_history.clear()
        self._clear_messages_area()

        messages = self.chat_storage.get_messages(conversation_id)

        if not messages:
            self._show_welcome()
            self._refresh_conversation_list()
            return

        for index, item in enumerate(messages):
            role = item["role"]
            content = item["content"]

            self.chat_history.append({
                "role": role,
                "text": content,
            })

            can_regenerate = (
                index == len(messages) - 1
                and role == "assistant"
                and index > 0
                and messages[index - 1]["role"] == "user"
            )

            self._add_message(
                content,
                role == "user",
                timestamp=item.get("created_at"),
                on_regenerate=(
                    self._regenerate_response if can_regenerate else None
                ),
            )

        self._refresh_conversation_list()

    def _show_welcome(self):
        self.welcome = QWidget()
        layout = QVBoxLayout(self.welcome)
        layout.setContentsMargins(16, 48, 16, 16)
        layout.setSpacing(10)

        emblem_row = QHBoxLayout()
        emblem = QLabel(APP_NAME[0])
        emblem.setObjectName("WelcomeEmblem")
        emblem.setFixedSize(56, 56)
        emblem.setAlignment(Qt.AlignmentFlag.AlignCenter)
        emblem_row.addStretch()
        emblem_row.addWidget(emblem)
        emblem_row.addStretch()
        layout.addLayout(emblem_row)

        layout.addSpacing(4)

        title = QLabel("How can I help you today?")
        title.setObjectName("WelcomeTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        text = QLabel(
            "Ask a question, launch an app, or use voice input below."
        )
        text.setObjectName("WelcomeText")
        text.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(title)
        layout.addWidget(text)
        layout.addSpacing(22)

        cards = QHBoxLayout()
        cards.setSpacing(12)

        for tag, card_title, description, prompt in SUGGESTIONS:
            card = SuggestionCard(tag, card_title, description)
            card.clicked.connect(
                lambda checked=False, s=prompt: self._use_suggestion(s)
            )
            cards.addWidget(card, 1)

        layout.addLayout(cards)
        self._insert_widget(self.welcome)

    def _use_suggestion(self, text):
        self.message_input.setText(text)
        self.message_input.setFocus()

    def _remove_welcome(self):
        if self.welcome is not None:
            self.messages_layout.removeWidget(self.welcome)
            self.welcome.hide()
            self.welcome.deleteLater()
            self.welcome = None

    def _show_thinking_indicator(self):
        self._remove_thinking_indicator()
        self.thinking_bubble = ThinkingBubble(app_name=APP_NAME)
        self._insert_widget(self.thinking_bubble)

    def _remove_thinking_indicator(self):
        if self.thinking_bubble is not None:
            self.thinking_bubble.stop()
            self.messages_layout.removeWidget(self.thinking_bubble)
            self.thinking_bubble.hide()
            self.thinking_bubble.deleteLater()
            self.thinking_bubble = None

    def _insert_widget(self, widget):
        # Insert before the stretch, then scroll to the bottom
        self.messages_layout.insertWidget(
            self.messages_layout.count() - 1,
            widget
        )
        QTimer.singleShot(0, self._scroll_to_bottom)

    def _scroll_to_bottom(self):
        bar = self.chat_scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    def _add_message(
        self, text, is_user, timestamp=None, on_regenerate=None
    ):
        row = MessageRow(
            text=text,
            is_user=is_user,
            app_name=APP_NAME,
            timestamp=timestamp,
            on_regenerate=on_regenerate,
        )
        self._insert_widget(row)

        if on_regenerate is not None:
            self.latest_assistant_row = row

        return row

    def _set_busy_controls(self, busy):
        self.send_button.setText(
            "Stop" if self.ai_worker is not None else "Send  ↵"
        )
        self.send_button.setEnabled(
            self.ai_worker is not None or not busy
        )
        self.send_button.setToolTip(
            "Stop generating response"
            if self.ai_worker is not None
            else "Send message"
        )
        self.message_input.setEnabled(not busy)
        self.new_chat_button.setEnabled(not busy)
        self.history_list.setEnabled(not busy)

    def _stop_ai_generation(self):
        if self.ai_worker is None:
            return

        if self.ai_worker.isRunning():
            self.ai_worker.cancel()
            self.send_button.setText("Stopping...")
            self.send_button.setEnabled(False)
            self._set_status(
                "AI response: stopping...",
                state="busy",
                sidebar_text="Stopping response",
            )


    def _send_message(self):
        if self.ai_worker is not None:
            self._stop_ai_generation()
            return

        text = self.message_input.text().strip()

        if not text:
            return

        if self.ai_worker is not None:
            return

        command = self.command_service.parse(text)

        if command is not None:
            result = self.application_service.launch(
                command["application"]
            )
            self._set_status(
                "Command: " + result["message"],
                state="ready" if result["success"] else "error",
            )

            if result["success"]:
                self.message_input.clear()

            return

        try:
            self.chat_storage.add_message(
                self.current_conversation_id,
                "user",
                text,
            )
        except Exception as error:
            print("NXT storage error:", error)
            self._set_status("Chat storage issue", state="error")
            return

        if self.latest_assistant_row is not None:
            self.latest_assistant_row.set_regenerate_enabled(False)
            self.latest_assistant_row = None

        self._refresh_conversation_list()
        self._remove_welcome()
        self._add_message(text, True)
        self.message_input.clear()

        history = [dict(item) for item in self.chat_history]
        self.chat_history.append({
            "role": "user",
            "text": text,
        })

        self.ai_request_succeeded = False
        self._closing = False
        self._set_status(
            "AI engine: thinking...",
            state="busy",
            sidebar_text="Generating reply",
        )
        self._set_busy_controls(True)
        self._show_thinking_indicator()

        self.ai_worker = AIWorker(
            text,
            history=history,
            parent=self,
        )

        self._set_busy_controls(True)
        self.ai_worker.response_ready.connect(self._handle_ai_response)
        self.ai_worker.command_ready.connect(self._handle_ai_command)
        self.ai_worker.cancelled.connect(self._handle_ai_cancelled)
        self.ai_worker.error_occurred.connect(self._handle_ai_error)
        self.ai_worker.finished.connect(self._on_worker_finished)
        self.ai_worker.start()

    def _regenerate_response(self):
        if self.ai_worker is not None or self._closing:
            return

        if len(self.chat_history) < 2:
            return

        previous_user = self.chat_history[-2]
        previous_assistant = self.chat_history[-1]

        if (
            previous_user["role"] != "user"
            or previous_assistant["role"] != "assistant"
        ):
            return

        prompt = previous_user["text"]
        history = [
            dict(item) for item in self.chat_history[:-2]
        ]

        self.regenerating = True
        self.ai_request_succeeded = False

        if self.latest_assistant_row is not None:
            self.latest_assistant_row.set_regenerate_enabled(False)

        self._set_status(
            "AI engine: regenerating...",
            state="busy",
            sidebar_text="Generating a new reply",
        )
        self._set_busy_controls(True)
        self._show_thinking_indicator()

        self.ai_worker = AIWorker(
            prompt,
            history=history,
            classify_commands=False,
            parent=self,
        )

        self._set_busy_controls(True)
        self.ai_worker.response_ready.connect(self._handle_ai_response)
        self.ai_worker.cancelled.connect(self._handle_ai_cancelled)
        self.ai_worker.error_occurred.connect(self._handle_ai_error)
        self.ai_worker.finished.connect(self._on_worker_finished)
        self.ai_worker.start()

    def _handle_ai_cancelled(self):
        self._remove_thinking_indicator()
        self._set_status(
            "AI response stopped",
            state="ready",
            sidebar_text="Response stopped",
        )

    def _handle_ai_response(self, reply):
        self._remove_thinking_indicator()

        if self.regenerating:
            try:
                self.chat_storage.replace_last_assistant_message(
                    self.current_conversation_id,
                    reply,
                )
            except Exception as error:
                print("NXT storage error:", error)

            if self.chat_history and self.chat_history[-1]["role"] == "assistant":
                self.chat_history[-1]["text"] = reply

            if self.latest_assistant_row is not None:
                self.messages_layout.removeWidget(
                    self.latest_assistant_row
                )
                self.latest_assistant_row.deleteLater()

            self.latest_assistant_row = None
            self._add_message(
                reply,
                False,
                on_regenerate=self._regenerate_response,
            )
            self.regenerating = False
        else:
            self._add_message(
                reply,
                False,
                on_regenerate=self._regenerate_response,
            )
            self.chat_history.append({
                "role": "assistant",
                "text": reply,
            })

            try:
                self.chat_storage.add_message(
                    self.current_conversation_id,
                    "assistant",
                    reply,
                )
            except Exception as error:
                print("NXT storage error:", error)

        self._refresh_conversation_list()
        self.ai_request_succeeded = True
        self._set_status(
            "AI engine: connected",
            state="ready",
            sidebar_text="Interface online",
        )

    def _handle_ai_command(self, application):
        result = self.application_service.launch(application)
        self._handle_ai_response(result["message"])

    def _handle_ai_error(self, error):
        print("NXT AI error:", error)
        self._remove_thinking_indicator()

        self._add_message(
            "I'm sorry, I couldn't get a response right now. "
            "Please check your internet connection and try again.",
            False
        )

        self._set_status(
            "AI engine: connection issue",
            state="error",
            sidebar_text="Connection issue",
        )

    def _on_worker_finished(self):
        self._remove_thinking_indicator()

        if self.regenerating and not self.ai_request_succeeded:
            self.regenerating = False
            if self.latest_assistant_row is not None:
                self.latest_assistant_row.set_regenerate_enabled(True)

        if self.ai_worker is not None:
            self.ai_worker.deleteLater()
            self.ai_worker = None

        if self._closing:
            self.close()
            return

        self._set_busy_controls(False)

        if self.ai_request_succeeded:
            self._set_status(
                "AI engine: connected",
                state="ready",
                sidebar_text="Interface online",
            )
        elif self.connection_status.text() == "AI engine: thinking...":
            self._set_status(
                "AI engine: connection issue",
                state="error",
                sidebar_text="Connection issue",
            )

        self.message_input.setFocus()






    def _new_chat(self):
        if self.ai_worker is not None:
            return

        try:
            new_conversation_id = self.chat_storage.create_conversation()
        except Exception as error:
            print("NXT storage error:", error)
            self._set_status("Chat storage issue", state="error")
            return

        self.current_conversation_id = new_conversation_id
        self.chat_history.clear()
        self._clear_messages_area()

        self._show_welcome()
        self._refresh_conversation_list()
        self._navigate(0)
        self.message_input.clear()
        self._set_status(
            "AI engine: connected",
            state="ready",
            sidebar_text="Interface online",
        )

    def closeEvent(self, event):
        ai_running = (
            self.ai_worker is not None and self.ai_worker.isRunning()
        )
        if ai_running:
            self._closing = True
            self._set_busy_controls(True)

            self._set_status(
                "NXT: finishing background tasks...",
                state="busy",
                sidebar_text="Closing...",
            )
            event.ignore()
            return

        if hasattr(self, "system_page"):
            self.system_page.stop_monitoring()

        if hasattr(self, "file_manager_page"):
            self.file_manager_page.stop_search()

        if hasattr(self, "reminder_timer"):
            self.reminder_timer.stop()

        if self.reminder_tray is not None:
            self.reminder_tray.hide()

        event.accept()
