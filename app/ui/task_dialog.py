from PySide6.QtCore import QDate, QDateTime, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDateTimeEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QVBoxLayout,
)


class TaskEditorDialog(QDialog):
    def __init__(self, parent=None, task=None):
        super().__init__(parent)
        self.task = task or {}

        self.setWindowTitle("Edit Task" if task else "Create Task")
        self.setMinimumWidth(440)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        heading = QLabel("Edit task" if task else "Create a task")
        heading.setObjectName("DialogHeading")
        layout.addWidget(heading)

        description = QLabel("Update the details and save your task.")
        description.setObjectName("DialogDescription")
        layout.addWidget(description)

        form = QFormLayout()
        form.setSpacing(12)

        self.title_input = QLineEdit(self.task.get("title", ""))
        self.title_input.setMaxLength(120)
        self.title_input.setPlaceholderText("What do you need to do?")
        form.addRow("Title", self.title_input)

        self.description_input = QPlainTextEdit()
        self.description_input.setPlainText(self.task.get("description", ""))
        self.description_input.setMaximumHeight(100)
        self.description_input.setPlaceholderText("Optional details")
        form.addRow("Description", self.description_input)

        self.due_date_enabled = QCheckBox("Set a due date")
        self.due_date_input = QDateEdit()
        self.due_date_input.setCalendarPopup(True)
        self.due_date_input.setDisplayFormat("dd MMM yyyy")
        self.due_date_input.setDate(QDate.currentDate())

        existing_due_date = self.task.get("due_date")
        if existing_due_date:
            parsed_date = QDate.fromString(existing_due_date, "yyyy-MM-dd")
            if parsed_date.isValid():
                self.due_date_input.setDate(parsed_date)
                self.due_date_enabled.setChecked(True)

        self.due_date_input.setEnabled(self.due_date_enabled.isChecked())
        self.due_date_enabled.toggled.connect(self.due_date_input.setEnabled)

        due_date_row = QVBoxLayout()
        due_date_row.addWidget(self.due_date_enabled)
        due_date_row.addWidget(self.due_date_input)
        form.addRow("Due date", due_date_row)

        self.reminder_enabled = QCheckBox("Set a reminder")
        self.reminder_input = QDateTimeEdit()
        self.reminder_input.setCalendarPopup(True)
        self.reminder_input.setDisplayFormat("dd MMM yyyy, hh:mm AP")
        self.reminder_input.setDateTime(QDateTime.currentDateTime())

        existing_reminder = self.task.get("reminder_at")
        if existing_reminder:
            parsed_reminder = QDateTime.fromString(
                existing_reminder,
                Qt.DateFormat.ISODate,
            )
            if parsed_reminder.isValid():
                self.reminder_input.setDateTime(parsed_reminder.toLocalTime())
                self.reminder_enabled.setChecked(True)

        self.reminder_input.setEnabled(self.reminder_enabled.isChecked())
        self.reminder_enabled.toggled.connect(self.reminder_input.setEnabled)

        reminder_row = QVBoxLayout()
        reminder_row.addWidget(self.reminder_enabled)
        reminder_row.addWidget(self.reminder_input)
        form.addRow("Reminder", reminder_row)

        self.priority_input = QComboBox()
        for label, value in (
            ("Low", "low"),
            ("Medium", "medium"),
            ("High", "high"),
        ):
            self.priority_input.addItem(label, value)
        priority_index = self.priority_input.findData(
            self.task.get("priority", "medium")
        )
        self.priority_input.setCurrentIndex(max(0, priority_index))
        form.addRow("Priority", self.priority_input)

        self.status_input = QComboBox()
        for label, value in (
            ("Pending", "pending"),
            ("In Progress", "in_progress"),
            ("Completed", "completed"),
        ):
            self.status_input.addItem(label, value)
        status_index = self.status_input.findData(
            self.task.get("status", "pending")
        )
        self.status_input.setCurrentIndex(max(0, status_index))
        form.addRow("Status", self.status_input)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.title_input.setFocus()

    def get_values(self):
        due_date = None
        if self.due_date_enabled.isChecked():
            due_date = self.due_date_input.date().toString("yyyy-MM-dd")

        return {
            "title": self.title_input.text(),
            "description": self.description_input.toPlainText(),
            "due_date": due_date,
            "reminder_at": (
                self.reminder_input.dateTime()
                .toPython()
                .astimezone()
                .isoformat(timespec="seconds")
                if self.reminder_enabled.isChecked()
                else None
            ),
            "priority": self.priority_input.currentData(),
            "status": self.status_input.currentData(),
        }
