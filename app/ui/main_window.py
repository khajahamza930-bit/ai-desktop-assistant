from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.ui.theme import APP_STYLE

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

        self._build_interface()
        self._connect_signals()
        self._show_welcome()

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

        layout.addStretch()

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

        self.connection_status = QLabel("AI engine: not connected")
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

        composer_layout.addWidget(self.message_input, 1)
        composer_layout.addWidget(self.send_button)
        layout.addWidget(composer)

        hint = QLabel(
            APP_NAME + " is in setup mode. AI replies will arrive in Phase 2."
        )
        hint.setObjectName("MutedText")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(hint)

        return page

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
        self.message_input.returnPressed.connect(self._send_message)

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

    # ---------- Chat ----------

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

        self._remove_welcome()
        self._add_message(text, True)
        self.message_input.clear()

        self._add_message(
            "The AI engine is not connected yet. "
            "Real replies will be added in Phase 2.",
            False
        )

    def _new_chat(self):
        self.welcome = None

        while self.messages_layout.count() > 1:
            item = self.messages_layout.takeAt(0)
            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

        self._show_welcome()
        self._navigate(0)
        self.message_input.clear()