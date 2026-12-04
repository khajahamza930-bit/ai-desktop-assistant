from datetime import datetime

from PySide6.QtCore import QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


from PySide6.QtWidgets import QTextBrowser


class FlowLayout(QLayout):
    """Layout that wraps child widgets across rows when horizontal space runs out."""

    def __init__(self, parent=None, margin=0, h_spacing=7, v_spacing=7):
        super().__init__(parent)
        self._items = []
        self._h_spacing = h_spacing
        self._v_spacing = v_spacing
        self.setContentsMargins(margin, margin, margin, margin)

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index):
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def clear_widgets(self):
        while self._items:
            item = self.takeAt(0)
            widget = item.widget() if item is not None else None
            if widget is not None:
                widget.deleteLater()

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._do_layout(QRect(0, 0, width, 0), test_only=True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        margins = self.contentsMargins()
        size += QSize(
            margins.left() + margins.right(),
            margins.top() + margins.bottom(),
        )
        return size

    def _do_layout(self, rect, test_only):
        margins = self.contentsMargins()
        effective = rect.adjusted(
            margins.left(), margins.top(), -margins.right(), -margins.bottom()
        )
        x = effective.x()
        y = effective.y()
        line_height = 0

        for item in self._items:
            next_x = x + item.sizeHint().width() + self._h_spacing
            if next_x - self._h_spacing > effective.right() and line_height > 0:
                x = effective.x()
                y = y + line_height + self._v_spacing
                next_x = x + item.sizeHint().width() + self._h_spacing
                line_height = 0

            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), item.sizeHint()))

            x = next_x
            line_height = max(line_height, item.sizeHint().height())

        return y + line_height - rect.y() + margins.bottom()


class ChatInput(QPlainTextEdit):
    """Auto-growing multi-line composer input (Enter sends, Shift+Enter adds newline)."""

    submit_requested = Signal()
    focus_changed = Signal(bool)

    def __init__(self, parent=None, min_height=40, max_height=124):
        super().__init__(parent)
        self._min_height = min_height
        self._max_height = max_height
        self.setObjectName("MessageInput")
        self.setTabChangesFocus(True)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.textChanged.connect(self._adjust_height)
        self._adjust_height()

    def text(self):
        return self.toPlainText()

    def setText(self, value):
        self.setPlainText(value)
        cursor = self.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.setTextCursor(cursor)

    def _adjust_height(self):
        doc = self.document()
        margins = self.contentsMargins()
        doc_height = doc.size().height()
        # QPlainTextEdit document size() returns line count when line-wrapped
        line_height = self.fontMetrics().lineSpacing()
        content_height = int(doc_height * line_height) + 18 + margins.top() + margins.bottom()
        target = max(self._min_height, min(self._max_height, content_height))
        self.setFixedHeight(target)

    def keyPressEvent(self, event):
        if (
            event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
            and not (event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        ):
            event.accept()
            self.submit_requested.emit()
            return
        super().keyPressEvent(event)

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.focus_changed.emit(True)

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.focus_changed.emit(False)


def format_message_time(iso_timestamp=None):
    """Format an ISO timestamp (or current time) as local HH:MM."""
    if iso_timestamp:
        try:
            dt = datetime.fromisoformat(iso_timestamp)
            if dt.tzinfo is not None:
                dt = dt.astimezone()
            return dt.strftime("%H:%M")
        except ValueError:
            pass
    return datetime.now().strftime("%H:%M")


class MessageRow(QWidget):
    """Chat message row with avatar badge, header, formatted content, and copy button."""

    def __init__(
        self,
        text,
        is_user,
        app_name="JARVIS",
        timestamp=None,
        parent=None,
        on_regenerate=None,
    ):
        super().__init__(parent)
        self._raw_text = text
        self._regenerate_button = None

        row_layout = QHBoxLayout(self)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(12)
        row_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        avatar = QLabel("U" if is_user else app_name[0])
        avatar.setObjectName(
            "AvatarBadgeUser" if is_user else "AvatarBadgeAssistant"
        )
        avatar.setFixedSize(30, 30)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)

        bubble = QFrame()
        bubble.setObjectName("UserBubble" if is_user else "AssistantBubble")
        bubble.setMaximumWidth(760)
        bubble.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum
        )

        bubble_layout = QVBoxLayout(bubble)
        bubble_layout.setContentsMargins(18, 13, 18, 14)
        bubble_layout.setSpacing(8)

        header = QHBoxLayout()
        header.setSpacing(8)

        sender = QLabel("You" if is_user else app_name)
        sender.setObjectName("SenderLabelUser" if is_user else "SenderLabel")
        header.addWidget(sender)

        time_label = QLabel(format_message_time(timestamp))
        time_label.setObjectName("MessageTime")
        header.addWidget(time_label)
        header.addStretch()

        if not is_user:
            self._copy_button = QPushButton("Copy")
            self._copy_button.setObjectName("CopyButton")
            self._copy_button.setCursor(Qt.CursorShape.PointingHandCursor)
            self._copy_button.setToolTip("Copy response")
            self._copy_button.clicked.connect(self._copy_text)
            header.addWidget(self._copy_button)

            if on_regenerate is not None:
                self._regenerate_button = QPushButton("Regenerate")
                self._regenerate_button.setObjectName("CopyButton")
                self._regenerate_button.setCursor(
                    Qt.CursorShape.PointingHandCursor
                )
                self._regenerate_button.setToolTip(
                    "Generate a new answer to the same prompt"
                )
                self._regenerate_button.clicked.connect(on_regenerate)
                header.addWidget(self._regenerate_button)

        bubble_layout.addLayout(header)

        if is_user:
            message = QLabel(text)
            message.setTextFormat(Qt.TextFormat.PlainText)
            message.setWordWrap(True)
            message.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )
        else:
            message = QTextBrowser()
            message.setMarkdown(text)
            message.setReadOnly(True)
            message.setOpenExternalLinks(True)
            message.setFrameShape(QFrame.Shape.NoFrame)
            message.setObjectName("MessageText")
            message.setMinimumHeight(42)
            message.setMaximumHeight(520)
            message.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Minimum,
            )
            message.setHorizontalScrollBarPolicy(
                Qt.ScrollBarPolicy.ScrollBarAsNeeded
            )
            message.setVerticalScrollBarPolicy(
                Qt.ScrollBarPolicy.ScrollBarAsNeeded
            )
            message.document().setDocumentMargin(0)
            message.document().setDefaultStyleSheet("""
                body {
                    color: #E8EBF0;
                }
                pre {
                    background-color: #232833;
                    border: 1px solid #303744;
                    padding: 12px;
                }
                code {
                    font-family: Consolas, monospace;
                    color: #91C9B0;
                }
                a {
                    color: #8AA9C8;
                }
            """)
            message.setStyleSheet(
                "QTextBrowser#MessageText {"
                " background: transparent;"
                " border: none;"
                " padding: 0px;"
                "}"
            )

        message.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
            | Qt.TextInteractionFlag.LinksAccessibleByMouse
        )
        bubble_layout.addWidget(message)

        if is_user:
            row_layout.addStretch()
            row_layout.addWidget(bubble)
            row_layout.addWidget(avatar, 0, Qt.AlignmentFlag.AlignTop)
        else:
            row_layout.addWidget(avatar, 0, Qt.AlignmentFlag.AlignTop)
            row_layout.addWidget(bubble)
            row_layout.addStretch()

    def set_regenerate_enabled(self, enabled):
        if self._regenerate_button is not None:
            self._regenerate_button.setEnabled(enabled)

    def _copy_text(self):
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(self._raw_text)
        self._copy_button.setText("Copied!")
        QTimer.singleShot(1400, self._reset_copy_label)

    def _reset_copy_label(self):
        self._copy_button.setText("Copy")


class ThinkingBubble(QWidget):
    """Animated typing indicator shown while waiting for the AI response."""

    def __init__(self, app_name="JARVIS", parent=None):
        super().__init__(parent)
        self._dots = 1

        row_layout = QHBoxLayout(self)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(10)

        avatar = QLabel(app_name[0])
        avatar.setObjectName("AvatarBadgeAssistant")
        avatar.setFixedSize(28, 28)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)

        bubble = QFrame()
        bubble.setObjectName("AssistantBubble")
        bubble_layout = QVBoxLayout(bubble)
        bubble_layout.setContentsMargins(16, 11, 18, 12)
        bubble_layout.setSpacing(4)

        sender = QLabel(app_name)
        sender.setObjectName("SenderLabel")
        bubble_layout.addWidget(sender)

        self._status_label = QLabel("Thinking.")
        self._status_label.setObjectName("MutedText")
        bubble_layout.addWidget(self._status_label)

        row_layout.addWidget(avatar, 0, Qt.AlignmentFlag.AlignTop)
        row_layout.addWidget(bubble)
        row_layout.addStretch()

        self._timer = QTimer(self)
        self._timer.setInterval(380)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _tick(self):
        self._dots = (self._dots % 3) + 1
        self._status_label.setText("Thinking" + "." * self._dots)

    def stop(self):
        self._timer.stop()


class SuggestionCard(QPushButton):
    """Two-line interactive card shown on the welcome screen."""

    def __init__(self, tag, title, description, parent=None):
        super().__init__(parent)
        self.setObjectName("SuggestionCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(88)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(4)

        tag_label = QLabel(tag.upper())
        tag_label.setObjectName("SuggestionTag")
        tag_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        title_label = QLabel(title)
        title_label.setObjectName("SuggestionTitle")
        title_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        desc_label = QLabel(description)
        desc_label.setObjectName("SuggestionDesc")
        desc_label.setWordWrap(True)
        desc_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        layout.addWidget(tag_label)
        layout.addWidget(title_label)
        layout.addWidget(desc_label)
        layout.addStretch()
