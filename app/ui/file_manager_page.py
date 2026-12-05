from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QThread, Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
    QHeaderView,
)

from app.services.file_manager_service import FileManagerService


class FileSearchWorker(QThread):
    results_ready = Signal(list)
    search_failed = Signal(str)

    def __init__(self, service, directory, query):
        super().__init__()
        self.service = service
        self.directory = directory
        self.query = query

    def run(self):
        try:
            results = self.service.search_files(
                self.directory,
                self.query,
                cancel_check=self.isInterruptionRequested,
            )
            if not self.isInterruptionRequested():
                self.results_ready.emit(results)
        except Exception as error:
            self.search_failed.emit(str(error))


class FileManagerPage(QWidget):
    def __init__(self, service=None):
        super().__init__()

        self.service = service or FileManagerService()
        self.current_path = None
        self.search_worker = None

        self._build_ui()
        self._connect_signals()
        self._load_initial_location()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)

        title = QLabel("File Manager")
        title.setObjectName("PageTitle")
        layout.addWidget(title)

        subtitle = QLabel(
            "Browse drives and folders, find files, and open them safely."
        )
        subtitle.setObjectName("MutedText")
        layout.addWidget(subtitle)

        navigation = QHBoxLayout()
        navigation.setSpacing(8)

        self.drive_selector = QComboBox()
        self.drive_selector.addItems(self.service.get_drives())
        self.drive_selector.setMinimumWidth(100)

        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText("Enter a folder path...")
        self.path_input.setClearButtonEnabled(True)

        self.up_button = QPushButton("Up")
        self.refresh_button = QPushButton("Refresh")

        navigation.addWidget(self.drive_selector)
        navigation.addWidget(self.path_input, 1)
        navigation.addWidget(self.up_button)
        navigation.addWidget(self.refresh_button)
        layout.addLayout(navigation)

        search_row = QHBoxLayout()
        search_row.setSpacing(8)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Search by file name or extension, e.g. .pdf or project"
        )
        self.search_input.setClearButtonEnabled(True)

        self.search_button = QPushButton("Search")
        self.clear_button = QPushButton("Clear")

        search_row.addWidget(self.search_input, 1)
        search_row.addWidget(self.search_button)
        search_row.addWidget(self.clear_button)
        layout.addLayout(search_row)

        self.file_tree = QTreeWidget()
        self.file_tree.setColumnCount(4)
        self.file_tree.setHeaderLabels(
            ["Name", "Type", "Size", "Last Modified"]
        )
        self.file_tree.setRootIsDecorated(False)
        self.file_tree.setAlternatingRowColors(True)
        self.file_tree.setSelectionMode(
            QTreeWidget.SelectionMode.SingleSelection
        )
        self.file_tree.header().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        self.file_tree.header().setSectionResizeMode(
            1, QHeaderView.ResizeMode.ResizeToContents
        )
        self.file_tree.header().setSectionResizeMode(
            2, QHeaderView.ResizeMode.ResizeToContents
        )
        self.file_tree.header().setSectionResizeMode(
            3, QHeaderView.ResizeMode.ResizeToContents
        )
        layout.addWidget(self.file_tree, 1)

        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("MutedText")
        layout.addWidget(self.status_label)

    def _connect_signals(self):
        self.path_input.returnPressed.connect(self.navigate_from_input)
        self.up_button.clicked.connect(self.navigate_up)
        self.refresh_button.clicked.connect(self.refresh)
        self.search_button.clicked.connect(self.start_search)
        self.search_input.returnPressed.connect(self.start_search)
        self.clear_button.clicked.connect(self.clear_search)
        self.file_tree.itemDoubleClicked.connect(self.open_selected_item)
        self.drive_selector.activated.connect(self._select_drive)

    def _load_initial_location(self):
        home = Path.home()
        if home.is_dir():
            self.navigate_to_path(str(home))
            return

        drives = self.service.get_drives()
        if drives:
            self.navigate_to_path(drives[0])
        else:
            self.status_label.setText("No accessible drives were found.")

    def _select_drive(self, index):
        drive = self.drive_selector.itemText(index)
        if drive:
            self.navigate_to_path(drive)

    def navigate_from_input(self):
        self.navigate_to_path(self.path_input.text().strip())

    def navigate_to_path(self, path):
        self.stop_search()

        try:
            result = self.service.list_directory(path)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Cannot open folder", str(error))
            return

        self.current_path = result["path"]
        self.path_input.setText(self.current_path)
        self._populate_entries(result["entries"])
        self.up_button.setEnabled(result["parent"] is not None)
        self.status_label.setText(
            f"{len(result['entries'])} items in {self.current_path}"
        )

    def _populate_entries(self, entries):
        self.file_tree.clear()

        for entry in entries:
            is_directory = entry["is_dir"]
            item_type = "Folder" if is_directory else (
                Path(entry["name"]).suffix.lower() or "File"
            )

            size = ""
            if not is_directory and entry["size"] is not None:
                size = self._format_size(entry["size"])

            try:
                modified = datetime.fromtimestamp(
                    entry["modified"]
                ).strftime("%d %b %Y, %H:%M")
            except (OSError, OverflowError, ValueError):
                modified = ""

            item = QTreeWidgetItem([
                entry["name"],
                item_type,
                size,
                modified,
            ])
            item.setData(
                0, Qt.ItemDataRole.UserRole, entry["path"]
            )
            item.setData(
                0, Qt.ItemDataRole.UserRole + 1, is_directory
            )
            self.file_tree.addTopLevelItem(item)

    @staticmethod
    def _format_size(size):
        units = ["B", "KB", "MB", "GB", "TB"]
        value = float(size)

        for unit in units:
            if value < 1024 or unit == units[-1]:
                return f"{value:.1f} {unit}"
            value /= 1024

        return f"{size} B"

    def navigate_up(self):
        if not self.current_path:
            return

        parent = str(Path(self.current_path).parent)
        if parent != self.current_path:
            self.navigate_to_path(parent)

    def refresh(self):
        if self.current_path:
            self.navigate_to_path(self.current_path)

    def open_selected_item(self, item, column):
        path = item.data(0, Qt.ItemDataRole.UserRole)
        is_directory = item.data(
            0, Qt.ItemDataRole.UserRole + 1
        )

        if not path:
            return

        if is_directory:
            self.navigate_to_path(path)
            return

        try:
            self.service.open_path(path)
            self.status_label.setText(f"Opened: {path}")
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Cannot open file", str(error))

    def start_search(self):
        if not self.current_path:
            return

        if self.search_worker is not None and self.search_worker.isRunning():
            return

        query = self.search_input.text().strip()
        if not query:
            self.status_label.setText("Enter a file name or extension to search.")
            return

        self.search_button.setEnabled(False)
        self.status_label.setText(
            f"Searching {self.current_path}..."
        )

        self.search_worker = FileSearchWorker(
            self.service, self.current_path, query
        )
        self.search_worker.results_ready.connect(self._show_search_results)
        self.search_worker.search_failed.connect(self._show_search_error)
        self.search_worker.finished.connect(self._search_finished)
        self.search_worker.start()

    def _show_search_results(self, results):
        self._populate_entries(results)
        self.status_label.setText(
            f"Found {len(results)} matching files (maximum 200 results)."
        )

    def _show_search_error(self, message):
        self.status_label.setText(f"Search failed: {message}")

    def _search_finished(self):
        self.search_button.setEnabled(True)
        self.search_worker = None

    def clear_search(self):
        self.stop_search()
        self.search_input.clear()
        self.refresh()

    def stop_search(self):
        worker = self.search_worker
        if worker is not None and worker.isRunning():
            worker.requestInterruption()
            worker.wait()
        self.search_worker = None
        self.search_button.setEnabled(True)