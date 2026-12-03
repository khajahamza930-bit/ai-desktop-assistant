from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from app.services.application_service import ApplicationService


class ShortcutEditorDialog(QDialog):
    def __init__(self, shortcut=None, parent=None):
        super().__init__(parent)

        self.shortcut = shortcut or {}
        self.values = None

        self.setWindowTitle(
            "Edit Shortcut" if shortcut else "New Shortcut"
        )
        self.setMinimumWidth(440)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(14)

        heading = QLabel(
            "Edit your shortcut" if shortcut else "Create a shortcut"
        )
        heading.setObjectName("DialogHeading")
        layout.addWidget(heading)

        description = QLabel(
            "Choose an application to launch or an AI prompt to run."
        )
        description.setObjectName("DialogDescription")
        description.setWordWrap(True)
        layout.addWidget(description)

        form = QFormLayout()
        form.setSpacing(12)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Example: Explain my code")
        self.name_input.setMaxLength(32)
        form.addRow("Shortcut name", self.name_input)

        self.type_combo = QComboBox()
        self.type_combo.addItem("Launch application", "application")
        self.type_combo.addItem("Send AI prompt", "ai")
        form.addRow("Action type", self.type_combo)

        self.application_combo = QComboBox()
        for app_id, details in ApplicationService.APPLICATIONS.items():
            self.application_combo.addItem(
                details["name"], app_id
            )
        form.addRow("Application", self.application_combo)

        self.prompt_input = QPlainTextEdit()
        self.prompt_input.setPlaceholderText(
            "Write the instructions JARVIS should follow..."
        )
        self.prompt_input.setMaximumHeight(130)
        form.addRow("AI prompt", self.prompt_input)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._accept_values)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.type_combo.currentIndexChanged.connect(
            self._update_fields
        )

        if shortcut:
            self.name_input.setText(shortcut.get("name", ""))

            action_index = self.type_combo.findData(
                shortcut.get("action_type")
            )
            if action_index >= 0:
                self.type_combo.setCurrentIndex(action_index)

            app_index = self.application_combo.findData(
                shortcut.get("target")
            )
            if app_index >= 0:
                self.application_combo.setCurrentIndex(app_index)

            self.prompt_input.setPlainText(
                shortcut.get("prompt") or ""
            )

        self._update_fields()

        self.setStyleSheet("""
            QDialog {
                background-color: #11151a;
                color: #e6ebee;
            }
            QLabel {
                color: #a9b3bb;
            }
            QLabel#DialogHeading {
                color: #e6ebee;
                font-size: 16pt;
                font-weight: 600;
            }
            QLabel#DialogDescription {
                color: #707c86;
            }
            QLineEdit, QComboBox, QPlainTextEdit {
                background-color: #151a1f;
                color: #e6ebee;
                border: 1px solid #303942;
                border-radius: 7px;
                padding: 8px;
                selection-background-color: #17513a;
            }
            QComboBox QAbstractItemView {
                background-color: #151a1f;
                color: #e6ebee;
                selection-background-color: #17513a;
            }
            QPushButton {
                background-color: #1b2127;
                color: #e6ebee;
                border: 1px solid #303942;
                border-radius: 7px;
                padding: 8px 14px;
            }
            QPushButton:hover {
                border-color: #22c7d6;
            }
        """)

    def _update_fields(self):
        is_application = (
            self.type_combo.currentData() == "application"
        )
        self.application_combo.setVisible(is_application)
        self.prompt_input.setVisible(not is_application)

    def _accept_values(self):
        name = self.name_input.text().strip()
        action_type = self.type_combo.currentData()

        if not name:
            QMessageBox.warning(
                self, "Missing name",
                "Enter a name for this shortcut."
            )
            return

        if action_type == "application":
            self.values = {
                "name": name,
                "action_type": action_type,
                "target": self.application_combo.currentData(),
                "prompt": None,
            }
        else:
            prompt = self.prompt_input.toPlainText().strip()

            if not prompt:
                QMessageBox.warning(
                    self, "Missing prompt",
                    "Enter an AI prompt for this shortcut."
                )
                return

            self.values = {
                "name": name,
                "action_type": action_type,
                "target": None,
                "prompt": prompt,
            }

        self.accept()


class ShortcutManagerDialog(QDialog):
    def __init__(self, shortcut_service, parent=None):
        super().__init__(parent)

        self.shortcut_service = shortcut_service
        self.shortcuts_changed = False

        self.setWindowTitle("JARVIS - Manage Shortcuts")
        self.resize(540, 520)
        self.setMinimumSize(460, 400)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)

        heading = QLabel("Manage shortcuts")
        heading.setObjectName("DialogHeading")
        layout.addWidget(heading)

        description = QLabel(
            "Your shortcuts are saved locally and remain available "
            "after restarting JARVIS."
        )
        description.setObjectName("DialogDescription")
        description.setWordWrap(True)
        layout.addWidget(description)

        self.shortcut_list = QListWidget()
        self.shortcut_list.setSpacing(5)
        layout.addWidget(self.shortcut_list, 1)

        actions = QHBoxLayout()

        self.add_button = QPushButton("Add")
        self.edit_button = QPushButton("Edit")
        self.delete_button = QPushButton("Delete")
        self.close_button = QPushButton("Close")

        self.add_button.clicked.connect(self._add_shortcut)
        self.edit_button.clicked.connect(self._edit_shortcut)
        self.delete_button.clicked.connect(self._delete_shortcut)
        self.close_button.clicked.connect(self.accept)

        actions.addWidget(self.add_button)
        actions.addWidget(self.edit_button)
        actions.addWidget(self.delete_button)
        actions.addStretch()
        actions.addWidget(self.close_button)

        layout.addLayout(actions)

        self.setStyleSheet("""
            QDialog {
                background-color: #11151a;
                color: #e6ebee;
            }
            QLabel {
                color: #a9b3bb;
            }
            QLabel#DialogHeading {
                color: #e6ebee;
                font-size: 16pt;
                font-weight: 600;
            }
            QLabel#DialogDescription {
                color: #707c86;
            }
            QListWidget {
                background-color: #151a1f;
                color: #e6ebee;
                border: 1px solid #303942;
                border-radius: 8px;
                padding: 6px;
            }
            QListWidget::item {
                padding: 10px;
                border-radius: 5px;
            }
            QListWidget::item:selected {
                background-color: #0f2a20;
                color: #3ddc97;
            }
            QPushButton {
                background-color: #1b2127;
                color: #e6ebee;
                border: 1px solid #303942;
                border-radius: 7px;
                padding: 8px 12px;
            }
            QPushButton:hover {
                border-color: #22c7d6;
            }
        """)

        self._refresh_list()

    def _refresh_list(self):
        self.shortcut_list.clear()

        for shortcut in self.shortcut_service.list_shortcuts():
            if shortcut["action_type"] == "application":
                action = "Application"
            else:
                action = "AI prompt"

            item = QListWidgetItem(
                f'{shortcut["name"]}    ·    {action}'
            )
            item.setData(
                Qt.ItemDataRole.UserRole,
                shortcut["id"]
            )
            self.shortcut_list.addItem(item)

    def _selected_shortcut(self):
        item = self.shortcut_list.currentItem()

        if item is None:
            QMessageBox.information(
                self, "Select a shortcut",
                "Select a shortcut first."
            )
            return None

        shortcut_id = item.data(Qt.ItemDataRole.UserRole)

        return next(
            (
                shortcut
                for shortcut in self.shortcut_service.list_shortcuts()
                if shortcut["id"] == shortcut_id
            ),
            None,
        )

    def _save_editor(self, shortcut=None):
        dialog = ShortcutEditorDialog(shortcut, self)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        values = dialog.values

        try:
            if shortcut:
                self.shortcut_service.update_shortcut(
                    shortcut["id"], **values
                )
            else:
                self.shortcut_service.add_shortcut(**values)
        except ValueError as error:
            QMessageBox.warning(
                self, "Shortcut not saved", str(error)
            )
            return

        self.shortcuts_changed = True
        self._refresh_list()

    def _add_shortcut(self):
        self._save_editor()

    def _edit_shortcut(self):
        shortcut = self._selected_shortcut()

        if shortcut is not None:
            self._save_editor(shortcut)

    def _delete_shortcut(self):
        shortcut = self._selected_shortcut()

        if shortcut is None:
            return

        answer = QMessageBox.question(
            self,
            "Delete shortcut",
            f'Delete "{shortcut["name"]}"?',
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            self.shortcut_service.delete_shortcut(shortcut["id"])
        except ValueError as error:
            QMessageBox.warning(
                self, "Shortcut not deleted", str(error)
            )
            return

        self.shortcuts_changed = True
        self._refresh_list()