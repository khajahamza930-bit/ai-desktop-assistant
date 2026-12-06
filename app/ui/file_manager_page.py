from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QFileInfo, QThread, Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFileIconProvider,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QMenu,
    QPushButton,
    QScrollArea,
    QTreeWidget,
    QTreeWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QHeaderView,
)

from app.services.file_manager_service import FileManagerService


class SortableFileItem(QTreeWidgetItem):
    """Tree item that sorts using the underlying file values."""

    def __lt__(self, other):
        tree = self.treeWidget()
        column = tree.sortColumn()

        left_group, left_value = self.sort_values[column]
        right_group, right_value = other.sort_values[column]

        if left_group != right_group:
            if tree.header().sortIndicatorOrder() == Qt.SortOrder.DescendingOrder:
                return left_group > right_group
            return left_group < right_group

        return left_value < right_value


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
        self.icon_provider = QFileIconProvider()
        self._clipboard_paths = []
        self._clipboard_operation = None
        self._keyboard_shortcuts = []

        self._build_ui()
        self._connect_signals()
        self._setup_keyboard_shortcuts()
        self._refresh_favorites()
        self._refresh_recent_visits()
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

        self.breadcrumb_scroll = QScrollArea()
        self.breadcrumb_scroll.setWidgetResizable(True)
        self.breadcrumb_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.breadcrumb_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self.breadcrumb_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.breadcrumb_scroll.setFixedHeight(38)

        self.breadcrumb_widget = QWidget()
        self.breadcrumb_layout = QHBoxLayout(self.breadcrumb_widget)
        self.breadcrumb_layout.setContentsMargins(0, 0, 0, 0)
        self.breadcrumb_layout.setSpacing(5)
        self.breadcrumb_layout.addStretch(1)

        self.breadcrumb_scroll.setWidget(self.breadcrumb_widget)
        layout.addWidget(self.breadcrumb_scroll)

        favorites_row = QHBoxLayout()
        favorites_row.setSpacing(8)

        favorites_label = QLabel("Favorites")
        favorites_label.setObjectName("MutedText")

        self.favorites_combo = QComboBox()
        self.favorites_combo.setMinimumWidth(180)
        self.favorites_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.favorites_combo.setMinimumContentsLength(24)

        self.add_favorite_button = QPushButton("Add Favorite")
        self.remove_favorite_button = QPushButton("Remove Favorite")

        favorites_row.addWidget(favorites_label)
        favorites_row.addWidget(self.favorites_combo, 1)
        favorites_row.addWidget(self.add_favorite_button)
        favorites_row.addWidget(self.remove_favorite_button)
        layout.addLayout(favorites_row)

        recent_row = QHBoxLayout()
        recent_row.setSpacing(8)

        recent_label = QLabel("Recently Visited")
        recent_label.setObjectName("MutedText")

        self.recent_visits_combo = QComboBox()
        self.recent_visits_combo.setMinimumWidth(180)
        self.recent_visits_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.recent_visits_combo.setMinimumContentsLength(24)

        recent_row.addWidget(recent_label)
        recent_row.addWidget(self.recent_visits_combo, 1)
        layout.addLayout(recent_row)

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

        actions_row = QHBoxLayout()
        actions_row.setSpacing(8)

        self.create_folder_button = QPushButton("Create Folder")
        self.rename_button = QPushButton("Rename")
        self.copy_button = QPushButton("Copy")
        self.move_button = QPushButton("Move")
        self.delete_button = QPushButton("Delete")
        self.preview_button = QPushButton("Preview")
        self.properties_button = QPushButton("Properties")

        actions_row.addWidget(self.create_folder_button)
        actions_row.addWidget(self.rename_button)
        actions_row.addWidget(self.copy_button)
        actions_row.addWidget(self.move_button)
        actions_row.addWidget(self.delete_button)
        actions_row.addWidget(self.preview_button)
        actions_row.addWidget(self.properties_button)
        actions_row.addStretch(1)
        layout.addLayout(actions_row)

        self.file_tree = QTreeWidget()
        self.file_tree.setColumnCount(4)
        self.file_tree.setHeaderLabels(
            ["Name", "Type", "Size", "Last Modified"]
        )
        self.file_tree.setRootIsDecorated(False)
        self.file_tree.setAlternatingRowColors(True)
        self.file_tree.setSelectionMode(
            QTreeWidget.SelectionMode.ExtendedSelection
        )
        self.file_tree.setSortingEnabled(True)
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

        status_row = QHBoxLayout()
        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("MutedText")

        self.selection_label = QLabel("0 items selected")
        self.selection_label.setObjectName("MutedText")

        status_row.addWidget(self.status_label, 1)
        status_row.addWidget(self.selection_label)
        layout.addLayout(status_row)

    def _connect_signals(self):
        self.path_input.returnPressed.connect(self.navigate_from_input)
        self.up_button.clicked.connect(self.navigate_up)
        self.refresh_button.clicked.connect(self.refresh)
        self.search_button.clicked.connect(self.start_search)
        self.search_input.returnPressed.connect(self.start_search)
        self.clear_button.clicked.connect(self.clear_search)
        self.create_folder_button.clicked.connect(self.create_folder)
        self.rename_button.clicked.connect(self.rename_selected)
        self.copy_button.clicked.connect(self.copy_selected)
        self.move_button.clicked.connect(self.move_selected)
        self.delete_button.clicked.connect(self.delete_selected)
        self.preview_button.clicked.connect(self.preview_selected)
        self.properties_button.clicked.connect(self.show_selected_properties)
        self.file_tree.itemDoubleClicked.connect(self.open_selected_item)
        self.file_tree.itemSelectionChanged.connect(
            self._update_selection_count
        )
        self.file_tree.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        self.file_tree.customContextMenuRequested.connect(
            self._show_context_menu
        )
        self.drive_selector.activated.connect(self._select_drive)
        self.favorites_combo.activated.connect(self._open_favorite)
        self.recent_visits_combo.activated.connect(self._open_recent_visit)
        self.add_favorite_button.clicked.connect(self.add_current_favorite)
        self.remove_favorite_button.clicked.connect(self.remove_selected_favorite)

    def _refresh_favorites(self):
        selected_path = self.favorites_combo.currentData()

        self.favorites_combo.blockSignals(True)
        self.favorites_combo.clear()
        self.favorites_combo.addItem("Saved folders", None)

        for favorite in self.service.list_favorites():
            self.favorites_combo.addItem(
                favorite["name"], favorite["path"]
            )

        if selected_path:
            index = self.favorites_combo.findData(selected_path)
            if index >= 0:
                self.favorites_combo.setCurrentIndex(index)

        self.favorites_combo.blockSignals(False)

    def _open_favorite(self, index):
        path = self.favorites_combo.itemData(index)
        if path:
            self.navigate_to_path(path)

    def add_current_favorite(self):
        if not self.current_path:
            QMessageBox.information(
                self, "Favorites", "Open a folder before adding a favorite."
            )
            return

        try:
            self.service.add_favorite(self.current_path)
        except (OSError, ValueError) as error:
            QMessageBox.information(self, "Favorites", str(error))
            return

        self._refresh_favorites()
        index = self.favorites_combo.findData(self.current_path)
        if index >= 0:
            self.favorites_combo.setCurrentIndex(index)

        self.status_label.setText("Folder added to Favorites.")

    def remove_selected_favorite(self):
        path = self.favorites_combo.currentData()
        if not path:
            QMessageBox.information(
                self, "Favorites", "Select a saved folder to remove."
            )
            return

        try:
            self.service.remove_favorite(path)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Favorites", str(error))
            return

        self._refresh_favorites()
        self.status_label.setText(
            "Favorite removed. Folder was not deleted."
        )


    def _refresh_recent_visits(self):
        selected_path = self.recent_visits_combo.currentData()

        self.recent_visits_combo.blockSignals(True)
        self.recent_visits_combo.clear()
        self.recent_visits_combo.addItem("Recently visited folders", None)

        for visit in self.service.list_recent_visits():
            self.recent_visits_combo.addItem(
                visit["name"], visit["path"]
            )

        if selected_path:
            index = self.recent_visits_combo.findData(selected_path)
            if index >= 0:
                self.recent_visits_combo.setCurrentIndex(index)

        self.recent_visits_combo.blockSignals(False)

    def _open_recent_visit(self, index):
        path = self.recent_visits_combo.itemData(index)
        if not path:
            return

        if not Path(path).is_dir():
            self._refresh_recent_visits()
            self.status_label.setText(
                "That folder is no longer available. Recent history was refreshed."
            )
            return

        self.navigate_to_path(path)

    def _create_context_menu(self, item):
        menu = QMenu(self)

        def add_action(label, callback):
            action = menu.addAction(label)
            action.triggered.connect(callback)
            return action

        add_action("Create Folder", self.create_folder)
        add_action("Refresh", self.refresh)

        selected_count = len(self.file_tree.selectedItems())

        if selected_count == 1 and item is not None:
            menu.addSeparator()
            add_action(
                "Open",
                lambda checked=False: self.open_selected_item(item, 0),
            )
            preview_action = add_action("Preview", self.preview_selected)
            is_directory = bool(
                item.data(0, Qt.ItemDataRole.UserRole + 1)
            )
            preview_action.setEnabled(not is_directory)
            add_action("Properties", self.show_selected_properties)
            menu.addSeparator()
            add_action("Rename", self.rename_selected)
            add_action("Copy", self.copy_selected)
            add_action("Move", self.move_selected)
            add_action("Delete", self.delete_selected)
        elif selected_count > 1:
            menu.addSeparator()
            add_action("Copy Selected", self.copy_selected)
            add_action("Move Selected", self.move_selected)
            add_action("Delete Selected", self.delete_selected)

        return menu

    def _show_context_menu(self, position):
        item = self.file_tree.itemAt(position)

        if item is not None:
            if not item.isSelected():
                self.file_tree.clearSelection()
                self.file_tree.setCurrentItem(item)
                item.setSelected(True)
        else:
            self.file_tree.clearSelection()
            self.file_tree.setCurrentItem(None)

        menu = self._create_context_menu(item)
        menu.exec(self.file_tree.viewport().mapToGlobal(position))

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
        self.service.record_recent_visit(self.current_path)
        self._refresh_recent_visits()
        self.path_input.setText(self.current_path)
        self._populate_entries(result["entries"])
        self.up_button.setEnabled(result["parent"] is not None)
        self._update_breadcrumbs()
        self.status_label.setText(
            f"{len(result['entries'])} items in {self.current_path}"
        )

    def _update_breadcrumbs(self):
        while self.breadcrumb_layout.count():
            item = self.breadcrumb_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        if not self.current_path:
            self.breadcrumb_layout.addStretch(1)
            return

        parts = Path(self.current_path).parts

        for index, part in enumerate(parts):
            if index:
                separator = QLabel("›")
                separator.setObjectName("MutedText")
                self.breadcrumb_layout.addWidget(separator)

            target = Path(*parts[:index + 1])
            button = QPushButton(part)
            button.setFlat(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setToolTip(str(target))

            is_current = index == len(parts) - 1
            button.setEnabled(not is_current)

            if is_current:
                button.setObjectName("BreadcrumbCurrent")

            button.clicked.connect(
                lambda checked=False, destination=str(target):
                    self.navigate_to_path(destination)
            )
            self.breadcrumb_layout.addWidget(button)

        self.breadcrumb_layout.addStretch(1)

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

            item = SortableFileItem([
                entry["name"],
                item_type,
                size,
                modified,
            ])
            item.sort_values = [
                (not is_directory, entry["name"].casefold()),
                (not is_directory, item_type.casefold()),
                (
                    not is_directory,
                    entry["name"].casefold()
                    if is_directory
                    else int(entry["size"] or 0),
                ),
                (
                    not is_directory,
                    entry["name"].casefold()
                    if is_directory
                    else float(entry["modified"]),
                ),
            ]
            item.setIcon(
                0, self.icon_provider.icon(QFileInfo(entry["path"]))
            )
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

    def _setup_keyboard_shortcuts(self):
        shortcuts = {
            "Ctrl+C": self.copy_to_clipboard,
            "Ctrl+X": self.cut_to_clipboard,
            "Ctrl+V": self.paste_from_clipboard,
            "Delete": self.delete_selected,
            "F2": self.rename_selected,
            "F5": self.refresh,
            "Alt+Up": self.navigate_up,
            "Ctrl+A": self.file_tree.selectAll,
        }

        for sequence, callback in shortcuts.items():
            shortcut = QShortcut(
                QKeySequence(sequence),
                self.file_tree,
            )
            shortcut.setContext(
                Qt.ShortcutContext.WidgetWithChildrenShortcut
            )
            shortcut.activated.connect(callback)
            self._keyboard_shortcuts.append(shortcut)

        self.file_tree.setToolTip(
            "Keyboard shortcuts: Ctrl+C copy, Ctrl+X cut, "
            "Ctrl+V paste, Delete delete, F2 rename, "
            "F5 refresh, Alt+Up parent folder, Ctrl+A select all."
        )

    def copy_to_clipboard(self):
        paths = self._selected_paths()
        if not paths:
            self.status_label.setText("Select files or folders to copy.")
            return

        self._clipboard_paths = list(paths)
        self._clipboard_operation = "copy"
        self.status_label.setText(
            f"Copied {len(paths)} item(s) to the file clipboard."
        )

    def cut_to_clipboard(self):
        paths = self._selected_paths()
        if not paths:
            self.status_label.setText("Select files or folders to move.")
            return

        self._clipboard_paths = list(paths)
        self._clipboard_operation = "move"
        self.status_label.setText(
            f"Cut {len(paths)} item(s) to the file clipboard."
        )

    def paste_from_clipboard(self):
        if not self._clipboard_paths or not self._clipboard_operation:
            self.status_label.setText("The file clipboard is empty.")
            return

        if not self.current_path:
            self.status_label.setText("Open a destination folder first.")
            return

        operation = self._clipboard_operation
        paths = list(self._clipboard_paths)
        succeeded = []
        failed = []

        self.stop_search()

        for path in paths:
            try:
                if operation == "copy":
                    self.service.copy_path(path, self.current_path)
                else:
                    self.service.move_path(path, self.current_path)
                succeeded.append(path)
            except (OSError, ValueError) as error:
                failed.append((Path(path).name, str(error)))

        if operation == "move" and succeeded:
            moved = set(succeeded)
            self._clipboard_paths = [
                path for path in self._clipboard_paths
                if path not in moved
            ]
            if not self._clipboard_paths:
                self._clipboard_operation = None

        if succeeded:
            verb = "Copied" if operation == "copy" else "Moved"
            self._finish_file_operation(
                f"{verb} {len(succeeded)} of {len(paths)} item(s)."
            )
        else:
            verb = "copied" if operation == "copy" else "moved"
            self.status_label.setText(
                f"No items could be {verb}. Check the selected destination."
            )

        if failed:
            details = "\n".join(
                f"- {name}: {error}" for name, error in failed
            )
            QMessageBox.warning(
                self,
                "Some items could not be pasted",
                (
                    f"{len(succeeded)} of {len(paths)} item(s) "
                    f"were processed.\n\n{details}"
                ),
            )

    def _selected_paths(self):
        paths = []
        for item in self.file_tree.selectedItems():
            path = item.data(0, Qt.ItemDataRole.UserRole)
            if path:
                paths.append(path)
        return paths

    def _selected_path(self):
        paths = self._selected_paths()
        if len(paths) != 1:
            message = (
                "Select a file or folder first."
                if not paths
                else "Select exactly one item for this action."
            )
            QMessageBox.information(self, "Select one item", message)
            return None

        return paths[0]

    def _update_selection_count(self):
        count = len(self.file_tree.selectedItems())
        label = "item" if count == 1 else "items"
        self.selection_label.setText(f"{count} {label} selected")

    def _finish_file_operation(self, message):
        self.refresh()
        self.status_label.setText(message)

    def create_folder(self):
        if not self.current_path:
            return

        name, accepted = QInputDialog.getText(
            self, "Create Folder", "Folder name:"
        )
        if not accepted or not name.strip():
            return

        self.stop_search()
        try:
            created = self.service.create_folder(self.current_path, name)
            self._finish_file_operation(f"Created folder: {created}")
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Cannot create folder", str(error))

    def rename_selected(self):
        path = self._selected_path()
        if not path:
            return

        current_name = Path(path).name
        new_name, accepted = QInputDialog.getText(
            self,
            "Rename",
            "New name:",
            QLineEdit.EchoMode.Normal,
            current_name,
        )
        if not accepted or not new_name.strip():
            return

        self.stop_search()
        try:
            renamed = self.service.rename_path(path, new_name)
            self._finish_file_operation(f"Renamed to: {renamed}")
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Cannot rename item", str(error))

    def _copy_or_move_selected(self, operation):
        paths = self._selected_paths()
        if not paths:
            QMessageBox.information(
                self, "Select items", "Select at least one file or folder."
            )
            return

        destination = QFileDialog.getExistingDirectory(
            self,
            "Choose destination folder",
            self.current_path or str(Path.home()),
        )
        if not destination:
            return

        self.stop_search()
        succeeded = []
        failed = []

        for path in paths:
            try:
                if operation == "copy":
                    result = self.service.copy_path(path, destination)
                else:
                    result = self.service.move_path(path, destination)
                succeeded.append(result)
            except (OSError, ValueError) as error:
                failed.append((Path(path).name, str(error)))

        action = "Copied" if operation == "copy" else "Moved"
        summary = f"{action} {len(succeeded)} of {len(paths)} selected items."

        if failed:
            failure_details = "\n".join(
                f"- {name}: {error}" for name, error in failed
            )
            QMessageBox.warning(
                self,
                f"{operation.title()} partially completed",
                f"{summary}\n\nFailed items:\n{failure_details}",
            )

        self._finish_file_operation(summary)

    def copy_selected(self):
        self._copy_or_move_selected("copy")

    def move_selected(self):
        self._copy_or_move_selected("move")

    def delete_selected(self):
        paths = self._selected_paths()
        if not paths:
            QMessageBox.information(
                self, "Select items", "Select at least one file or folder."
            )
            return

        names = [Path(path).name for path in paths]
        preview_names = "\n".join(f"- {name}" for name in names[:8])
        if len(names) > 8:
            preview_names += f"\n- ...and {len(names) - 8} more"

        answer = QMessageBox.question(
            self,
            "Permanently Delete",
            (
                f"Are you sure you want to permanently delete "
                f"{len(paths)} selected item(s)?\n\n"
                f"{preview_names}\n\n"
                "Folders and all their contents will also be deleted. "
                "This action cannot be undone."
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.stop_search()
        succeeded = []
        failed = []

        for path in paths:
            try:
                self.service.delete_path(path)
                succeeded.append(path)
            except (OSError, ValueError) as error:
                failed.append((Path(path).name, str(error)))

        summary = f"Deleted {len(succeeded)} of {len(paths)} selected items."

        if failed:
            failure_details = "\n".join(
                f"- {name}: {error}" for name, error in failed
            )
            QMessageBox.warning(
                self,
                "Some items could not be deleted",
                f"{summary}\n\nFailed items:\n{failure_details}",
            )

        self._finish_file_operation(summary)

    def preview_selected(self):
        path = self._selected_path()
        if not path:
            return

        try:
            content = self.service.read_preview(path)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Cannot preview file", str(error))
            return

        dialog = QDialog(self)
        dialog.setWindowTitle(f"Preview - {Path(path).name}")
        dialog.resize(760, 560)

        layout = QVBoxLayout(dialog)
        heading = QLabel(Path(path).name)
        heading.setObjectName("PageTitle")
        layout.addWidget(heading)

        editor = QTextEdit()
        editor.setReadOnly(True)
        editor.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        editor.setPlainText(content)
        layout.addWidget(editor, 1)

        close_button = QPushButton("Close")
        close_button.clicked.connect(dialog.accept)
        layout.addWidget(close_button)

        dialog.exec()

    def show_selected_properties(self):
        path = self._selected_path()
        if not path:
            return

        try:
            details = self.service.get_file_details(path)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Cannot read properties", str(error))
            return

        size = (
            "Folder"
            if details["size"] is None
            else self._format_size(details["size"])
        )

        try:
            modified = datetime.fromtimestamp(
                details["modified"]
            ).strftime("%d %b %Y, %H:%M:%S")
        except (OSError, OverflowError, ValueError):
            modified = "Unavailable"

        message = (
            f"Name: {details['name']}\n\n"
            f"Type: {details['type']}\n\n"
            f"Size: {size}\n\n"
            f"Modified: {modified}\n\n"
            f"Location: {details['path']}"
        )

        QMessageBox.information(self, "File Properties", message)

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
