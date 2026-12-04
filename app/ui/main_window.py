from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.ui.theme import APP_STYLE
from app.services.ai_worker import AIWorker
from app.services.chat_storage import ChatStorage
from app.services.application_service import ApplicationService
from app.services.command_service import CommandService
from app.services.voice_worker import VoiceWorker
from app.services.shortcut_service import ShortcutService
from app.ui.shortcut_dialog import ShortcutManagerDialog

APP_NAME = "JARVIS"

# (page name, small text under the title)
PAGES = [
    ("Chat", "Ask questions and give commands"),
    ("Tasks", "Notes, reminders and daily planning"),
    ("Settings", "Preferences and configuration"),
]

SUGGESTIONS = [
    "Open VS Code",
    "Show system info",
    "Help debug my code",
]


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(APP_NAME + " - AI Desktop Assistant")
        self.resize(1280, 800)
        self.setMinimumSize(950, 650)
        self.setStyleSheet(APP_STYLE)

        self.nav_buttons = {}
        self.welcome = None
        self.chat_history = []
        self.chat_storage = ChatStorage()
        self.current_conversation_id = None
        self.ai_worker = None
        self.voice_worker = None
        self.command_service = CommandService()
        self.application_service = ApplicationService()
        self.shortcut_service = ShortcutService(self.chat_storage.db_path)
        self.ai_request_succeeded = False
        self._closing = False

        self._build_interface()
        self._connect_signals()
        self._restore_latest_conversation()

    # ---------- Building the interface ----------

    def _build_interface(self):
        root = QWidget()
        root.setObjectName("Root")
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        root_layout.addWidget(self._build_sidebar())

        workspace = QWidget()
        workspace.setObjectName("Workspace")
        workspace_layout = QVBoxLayout(workspace)
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(0)

        workspace_layout.addWidget(self._build_topbar())

        self.pages = QStackedWidget()
        self.pages.addWidget(self._build_chat_page())
        self.pages.addWidget(self._build_placeholder_page(
            "Tasks",
            "Notes, reminders and tasks will be built in Phase 5."
        ))
        self.pages.addWidget(self._build_placeholder_page(
            "Settings",
            "AI provider, API key and voice settings will be added here."
        ))
        workspace_layout.addWidget(self.pages, 1)

        root_layout.addWidget(workspace, 1)
        self.setCentralWidget(root)

    def _build_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(240)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(16, 22, 16, 18)
        layout.setSpacing(6)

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

        layout.addSpacing(26)

        self.new_chat_button = QPushButton("+  New chat")
        self.new_chat_button.setObjectName("PrimaryButton")
        self.new_chat_button.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self.new_chat_button)

        layout.addSpacing(22)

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

        history_label = QLabel("CHAT HISTORY")
        history_label.setObjectName("SectionLabel")
        layout.addSpacing(18)
        layout.addWidget(history_label)

        self.history_list = QListWidget()
        self.history_list.setObjectName("HistoryList")
        self.history_list.setMinimumHeight(100)
        self.history_list.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.history_list.setToolTip("Your saved conversations")
        layout.addWidget(self.history_list, 1)

        # Status card at the bottom
        status_card = QFrame()
        status_card.setObjectName("StatusCard")
        status_layout = QHBoxLayout(status_card)
        status_layout.setContentsMargins(12, 10, 12, 10)
        status_layout.setSpacing(8)

        dot = QLabel("\u25CF")
        dot.setObjectName("StatusDot")
        text = QLabel("Interface online")
        text.setObjectName("StatusText")

        status_layout.addWidget(dot)
        status_layout.addWidget(text)
        status_layout.addStretch()
        layout.addWidget(status_card)

        return sidebar

    def _build_topbar(self):
        topbar = QFrame()
        topbar.setObjectName("TopBar")
        topbar.setFixedHeight(78)

        layout = QHBoxLayout(topbar)
        layout.setContentsMargins(34, 0, 34, 0)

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

        layout.addLayout(title_box)
        layout.addStretch()
        layout.addWidget(self.connection_status)

        return topbar

    def _build_chat_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 10, 40, 18)
        layout.setSpacing(12)

        self.chat_scroll = QScrollArea()
        self.chat_scroll.setWidgetResizable(True)
        self.chat_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.chat_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.messages_container = QWidget()
        self.messages_container.setObjectName("MessagesArea")
        self.messages_layout = QVBoxLayout(self.messages_container)
        self.messages_layout.setContentsMargins(4, 16, 4, 16)
        self.messages_layout.setSpacing(14)
        self.messages_layout.addStretch()

        self.chat_scroll.setWidget(self.messages_container)
        layout.addWidget(self.chat_scroll, 1)
        layout.addWidget(self._build_quick_actions())

        # Message box at the bottom
        composer = QFrame()
        composer.setObjectName("Composer")
        composer_layout = QHBoxLayout(composer)
        composer_layout.setContentsMargins(8, 6, 8, 6)
        composer_layout.setSpacing(8)

        self.message_input = QLineEdit()
        self.message_input.setObjectName("MessageInput")
        self.message_input.setPlaceholderText("Ask something or type a message...")

        self.send_button = QPushButton("Send")
        self.send_button.setObjectName("PrimaryButton")
        self.send_button.setCursor(Qt.CursorShape.PointingHandCursor)

        self.mic_button = QPushButton("Mic")
        self.mic_button.setObjectName("MicButton")
        self.mic_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mic_button.setToolTip("Start voice input")

        composer_layout.addWidget(self.message_input, 1)
        composer_layout.addWidget(self.mic_button)
        composer_layout.addWidget(self.send_button)
        layout.addWidget(composer)

        hint = QLabel(
            APP_NAME + " is ready. Ask a question to get started."
        )
        hint.setObjectName("MutedText")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(hint)

        return page

    def _build_quick_actions(self):
        panel = QFrame()
        panel.setObjectName("QuickActionsPanel")

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(12, 9, 12, 9)
        layout.setSpacing(7)

        heading_row = QHBoxLayout()
        heading = QLabel("QUICK ACTIONS")
        heading.setObjectName("QuickActionsHeading")

        self.manage_shortcuts_button = QPushButton("Manage")
        self.manage_shortcuts_button.setObjectName("QuickManageButton")
        self.manage_shortcuts_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        heading_row.addWidget(heading)
        heading_row.addStretch()
        heading_row.addWidget(self.manage_shortcuts_button)
        layout.addLayout(heading_row)

        app_row = QHBoxLayout()
        app_row.setSpacing(7)

        app_label = QLabel("APPS")
        app_label.setObjectName("QuickActionsLabel")
        app_label.setFixedWidth(72)
        app_row.addWidget(app_label)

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
            app_row.addWidget(button)

        layout.addLayout(app_row)

        ai_row = QHBoxLayout()
        ai_row.setSpacing(7)

        ai_label = QLabel("AI TOOLS")
        ai_label.setObjectName("QuickActionsLabel")
        ai_label.setFixedWidth(72)
        ai_row.addWidget(ai_label)

        ai_actions = [
            (
                "Explain",
                "Help me understand a programming concept "
                "step by step.",
            ),
            (
                "Summarize",
                "Help me summarize a piece of text. "
                "Ask me to paste it.",
            ),
            (
                "Translate",
                "Help me translate text. Ask me for the text "
                "and target language.",
            ),
            (
                "Improve Writing",
                "Help me improve a piece of writing. "
                "Ask me to paste it.",
            ),
        ]

        for name, prompt in ai_actions:
            button = self._create_quick_button(name)
            button.clicked.connect(
                lambda checked=False, value=prompt:
                    self._run_ai_shortcut(value)
            )
            ai_row.addWidget(button)

        layout.addLayout(ai_row)

        custom_row = QHBoxLayout()
        custom_row.setSpacing(7)

        custom_label = QLabel("MY SHORTCUTS")
        custom_label.setObjectName("QuickActionsLabel")
        custom_label.setFixedWidth(72)
        custom_row.addWidget(custom_label)

        self.custom_shortcuts_layout = QHBoxLayout()
        self.custom_shortcuts_layout.setSpacing(7)
        self.custom_shortcuts_layout.addStretch()
        custom_row.addLayout(self.custom_shortcuts_layout, 1)

        layout.addLayout(custom_row)

        panel.setStyleSheet("""
            QFrame#QuickActionsPanel {
                background-color: #11171b;
                border: 1px solid #263139;
                border-radius: 10px;
            }
            QLabel#QuickActionsHeading {
                color: #e6ebee;
                font-size: 9pt;
                font-weight: 600;
                letter-spacing: 1px;
            }
            QLabel#QuickActionsLabel {
                color: #707c86;
                font-size: 8pt;
                font-weight: 600;
            }
            QPushButton#QuickActionButton {
                background-color: #192127;
                color: #cbd5da;
                border: 1px solid #303b43;
                border-radius: 6px;
                padding: 6px 10px;
                min-height: 24px;
            }
            QPushButton#QuickActionButton:hover {
                background-color: #1c302a;
                color: #3ddc97;
                border-color: #276348;
            }
            QPushButton#QuickManageButton {
                background-color: #0f2a20;
                color: #3ddc97;
                border: 1px solid #17513a;
                border-radius: 6px;
                padding: 5px 12px;
            }
            QPushButton#QuickManageButton:hover {
                background-color: #173b2c;
            }
        """)

        self._refresh_custom_shortcuts()
        return panel

    @staticmethod
    def _create_quick_button(name):
        button = QPushButton(name)
        button.setObjectName("QuickActionButton")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        return button

    def _run_application_shortcut(self, application_id):
        result = self.application_service.launch(application_id)
        self.connection_status.setText(
            "Quick action: " + result["message"]
        )

    def _run_ai_shortcut(self, prompt):
        if self.ai_worker is not None or self.voice_worker is not None:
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
            self.connection_status.setText(
                "Quick action: shortcut not found"
            )
            self._refresh_custom_shortcuts()
            return

        if shortcut["action_type"] == "application":
            self._run_application_shortcut(shortcut["target"])
        else:
            self._run_ai_shortcut(shortcut["prompt"])

    def _refresh_custom_shortcuts(self):
        if not hasattr(self, "custom_shortcuts_layout"):
            return

        while self.custom_shortcuts_layout.count() > 1:
            item = self.custom_shortcuts_layout.takeAt(0)
            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

        shortcuts = self.shortcut_service.list_shortcuts()

        for shortcut in shortcuts:
            button = self._create_quick_button(shortcut["name"])
            button.setToolTip(
                "Run " + shortcut["name"]
            )
            button.clicked.connect(
                lambda checked=False, value=shortcut["id"]:
                    self._run_custom_shortcut(value)
            )
            self.custom_shortcuts_layout.insertWidget(
                self.custom_shortcuts_layout.count() - 1,
                button,
            )

        if not shortcuts:
            empty_label = QLabel("No custom shortcuts yet")
            empty_label.setObjectName("MutedText")
            self.custom_shortcuts_layout.insertWidget(
                0, empty_label
            )

    def _open_shortcut_manager(self):
        dialog = ShortcutManagerDialog(
            self.shortcut_service,
            self,
        )
        dialog.exec()

        if dialog.shortcuts_changed:
            self._refresh_custom_shortcuts()
            self.connection_status.setText(
                "Quick actions: shortcuts updated"
            )

    def _build_placeholder_page(self, title, description):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        heading = QLabel(title)
        heading.setObjectName("WelcomeTitle")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)

        message = QLabel(description)
        message.setObjectName("WelcomeText")
        message.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(heading)
        layout.addSpacing(8)
        layout.addWidget(message)

        return page

    # ---------- Signals ----------

    def _connect_signals(self):
        self.new_chat_button.clicked.connect(self._new_chat)
        self.send_button.clicked.connect(self._send_message)
        self.mic_button.clicked.connect(self._toggle_voice_input)
        self.manage_shortcuts_button.clicked.connect(
            self._open_shortcut_manager
        )
        self.message_input.returnPressed.connect(self._send_message)
        self.history_list.itemClicked.connect(self._open_conversation_item)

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

        self.history_list.blockSignals(True)
        self.history_list.clear()

        active_row = -1

        for index, conversation in enumerate(conversations):
            title = conversation["title"] or "New Chat"
            item = QListWidgetItem(title)
            item.setData(
                Qt.ItemDataRole.UserRole,
                conversation["id"],
            )
            item.setToolTip(title)
            self.history_list.addItem(item)

            if conversation["id"] == self.current_conversation_id:
                active_row = index

        self.history_list.setCurrentRow(active_row)
        self.history_list.blockSignals(False)
        self.history_list.setEnabled(self.ai_worker is None)

    def _open_conversation_item(self, item):
        if self.ai_worker is not None:
            return

        conversation_id = item.data(Qt.ItemDataRole.UserRole)

        if not conversation_id:
            return

        if conversation_id == self.current_conversation_id:
            return

        self._load_conversation(conversation_id)
        self._navigate(0)

    # ---------- Chat ----------

    def _restore_latest_conversation(self):
        conversations = self.chat_storage.list_conversations()

        if conversations:
            self._load_conversation(conversations[0]["id"])
        else:
            self.current_conversation_id = (
                self.chat_storage.create_conversation()
            )
            self._show_welcome()
            self._refresh_conversation_list()

    def _load_conversation(self, conversation_id):
        self.current_conversation_id = conversation_id
        self.chat_history.clear()
        self.welcome = None

        while self.messages_layout.count() > 1:
            item = self.messages_layout.takeAt(0)
            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

        messages = self.chat_storage.get_messages(conversation_id)

        if not messages:
            self._show_welcome()
            self._refresh_conversation_list()
            return

        for item in messages:
            role = item["role"]
            content = item["content"]

            self.chat_history.append({
                "role": role,
                "text": content,
            })

            self._add_message(content, role == "user")

        self._refresh_conversation_list()

    def _show_welcome(self):
        self.welcome = QWidget()
        layout = QVBoxLayout(self.welcome)
        layout.setContentsMargins(0, 60, 0, 0)
        layout.setSpacing(8)

        title = QLabel("How can I help you today?")
        title.setObjectName("WelcomeTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        text = QLabel("Type a message below, or start with one of these.")
        text.setObjectName("WelcomeText")
        text.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(title)
        layout.addWidget(text)
        layout.addSpacing(26)

        cards = QHBoxLayout()
        cards.setSpacing(14)

        for suggestion in SUGGESTIONS:
            card = QPushButton(suggestion)
            card.setObjectName("SuggestionCard")
            card.setCursor(Qt.CursorShape.PointingHandCursor)
            card.setMinimumHeight(60)
            card.clicked.connect(
                lambda checked=False, s=suggestion: self._use_suggestion(s)
            )
            cards.addWidget(card)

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

    def _add_message(self, text, is_user):
        bubble = QFrame()
        bubble.setObjectName("UserBubble" if is_user else "AssistantBubble")
        bubble.setMaximumWidth(640)

        bubble_layout = QVBoxLayout(bubble)
        bubble_layout.setContentsMargins(16, 12, 16, 12)
        bubble_layout.setSpacing(4)

        if not is_user:
            sender = QLabel(APP_NAME)
            sender.setObjectName("SenderLabel")
            bubble_layout.addWidget(sender)

        message = QLabel(text)
        message.setObjectName("MessageText")
        message.setWordWrap(True)
        message.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        bubble_layout.addWidget(message)

        # Row: user on the right, assistant on the left
        row = QWidget()
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)

        if is_user:
            row_layout.addStretch()
            row_layout.addWidget(bubble)
        else:
            row_layout.addWidget(bubble)
            row_layout.addStretch()

        self._insert_widget(row)

    def _send_message(self):
        text = self.message_input.text().strip()

        if not text:
            return

        if self.ai_worker is not None or self.voice_worker is not None:
            return

        command = self.command_service.parse(text)

        if command is not None:
            result = self.application_service.launch(
                command["application"]
            )
            self.connection_status.setText(
                "Command: " + result["message"]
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
            print("JARVIS storage error:", error)
            self.connection_status.setText("Chat storage issue")
            return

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
        self.connection_status.setText("AI engine: thinking...")
        self.send_button.setEnabled(False)
        self.mic_button.setEnabled(False)
        self.message_input.setEnabled(False)
        self.new_chat_button.setEnabled(False)
        self.history_list.setEnabled(False)

        self.ai_worker = AIWorker(
            text,
            history=history,
            parent=self,
        )

        self.ai_worker.response_ready.connect(self._handle_ai_response)
        self.ai_worker.error_occurred.connect(self._handle_ai_error)
        self.ai_worker.finished.connect(self._on_worker_finished)
        self.ai_worker.start()

    def _handle_ai_response(self, reply):
        self._add_message(reply, False)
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
            print("JARVIS storage error:", error)

        self._refresh_conversation_list()
        self.ai_request_succeeded = True
        self.connection_status.setText("AI engine: connected")

    def _handle_ai_error(self, error):
        print("JARVIS AI error:", error)

        self._add_message(
            "I'm sorry, I couldn't get a response right now. "
            "Please check your internet connection and try again.",
            False
        )

        self.connection_status.setText("AI engine: connection issue")

    def _on_worker_finished(self):
        if self.ai_worker is not None:
            self.ai_worker.deleteLater()
            self.ai_worker = None

        if self._closing:
            if self.voice_worker is None or not self.voice_worker.isRunning():
                self.close()
            return

        self.send_button.setEnabled(True)
        self.mic_button.setEnabled(True)
        self.message_input.setEnabled(True)
        self.new_chat_button.setEnabled(True)
        self.history_list.setEnabled(True)

        if self.ai_request_succeeded:
            self.connection_status.setText("AI engine: connected")
        elif self.connection_status.text() == "AI engine: thinking...":
            self.connection_status.setText("AI engine: connection issue")

        self.message_input.setFocus()

    def _toggle_voice_input(self):
        if self._closing or self.ai_worker is not None:
            return

        if self.voice_worker is not None:
            if self.voice_worker.isRunning():
                self.voice_worker.stop()
                self.mic_button.setText("Stopping...")
                self.mic_button.setEnabled(False)
                self.connection_status.setText("Voice input: stopping...")
            return

        self.voice_worker = VoiceWorker(parent=self)
        self.voice_worker.listening_started.connect(
            self._on_voice_listening_started
        )
        self.voice_worker.transcription_ready.connect(
            self._handle_voice_transcription
        )
        self.voice_worker.error_occurred.connect(
            self._handle_voice_error
        )
        self.voice_worker.finished.connect(
            self._on_voice_worker_finished
        )

        self.send_button.setEnabled(False)
        self.message_input.setEnabled(False)
        self.new_chat_button.setEnabled(False)
        self.history_list.setEnabled(False)

        self.mic_button.setText("Stop")
        self.mic_button.setToolTip("Stop voice recording")
        self.connection_status.setText("Voice input: starting...")
        self.voice_worker.start()

    def _on_voice_listening_started(self):
        self.connection_status.setText("Voice input: listening...")

    def _handle_voice_transcription(self, text):
        transcription = text.strip() if isinstance(text, str) else ""

        if not transcription:
            self.connection_status.setText(
                "Voice input: no speech detected"
            )
            return

        self.message_input.setText(transcription)

        command = self.command_service.parse(transcription)

        if command is not None:
            result = self.application_service.launch(
                command["application"]
            )
            self.connection_status.setText(
                "Voice command: " + result["message"]
            )
            return

        self.connection_status.setText(
            "Voice input: transcription ready"
        )

    def _handle_voice_error(self, error):
        print("JARVIS voice error:", error)
        self.connection_status.setText("Voice input: microphone issue")

    def _on_voice_worker_finished(self):
        if self.voice_worker is not None:
            self.voice_worker.deleteLater()
            self.voice_worker = None

        if self._closing:
            if self.ai_worker is None or not self.ai_worker.isRunning():
                self.close()
            return

        self.mic_button.setText("Mic")
        self.mic_button.setToolTip("Start voice input")
        self.mic_button.setEnabled(True)

        self.send_button.setEnabled(True)
        self.message_input.setEnabled(True)
        self.new_chat_button.setEnabled(True)
        self.history_list.setEnabled(True)

        if self.connection_status.text() in (
            "Voice input: starting...",
            "Voice input: stopping...",
            "Voice input: listening...",
        ):
            self.connection_status.setText("AI engine: connected")

        self.message_input.setFocus()

    def _new_chat(self):
        if self.ai_worker is not None or self.voice_worker is not None:
            return

        try:
            new_conversation_id = self.chat_storage.create_conversation()
        except Exception as error:
            print("JARVIS storage error:", error)
            self.connection_status.setText("Chat storage issue")
            return

        self.current_conversation_id = new_conversation_id
        self.chat_history.clear()
        self.welcome = None

        while self.messages_layout.count() > 1:
            item = self.messages_layout.takeAt(0)
            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

        self._show_welcome()
        self._refresh_conversation_list()
        self._navigate(0)
        self.message_input.clear()
        self.connection_status.setText("AI engine: connected")

    def closeEvent(self, event):
        ai_running = (
            self.ai_worker is not None and self.ai_worker.isRunning()
        )
        voice_running = (
            self.voice_worker is not None and self.voice_worker.isRunning()
        )

        if ai_running or voice_running:
            self._closing = True

            self.send_button.setEnabled(False)
            self.mic_button.setEnabled(False)
            self.message_input.setEnabled(False)
            self.new_chat_button.setEnabled(False)
            self.history_list.setEnabled(False)

            if voice_running:
                self.voice_worker.stop()

            self.connection_status.setText(
                "JARVIS: finishing background tasks..."
            )
            event.ignore()
            return

        event.accept()