import os

import pytest


@pytest.fixture(scope="session")
def qapp():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    application = QApplication.instance() or QApplication([])
    yield application


@pytest.fixture
def file_manager(qapp, tmp_path):
    from app.services.file_manager_service import FileManagerService
    from app.ui.file_manager_page import FileManagerPage

    page = FileManagerPage(service=FileManagerService())
    page.navigate_to_path(str(tmp_path))
    yield page
    page.close()
    page.deleteLater()


def select_path(page, target):
    from PySide6.QtCore import Qt

    expected = str(target.resolve())
    for index in range(page.file_tree.topLevelItemCount()):
        item = page.file_tree.topLevelItem(index)
        if item.data(0, Qt.ItemDataRole.UserRole) == expected:
            item.setSelected(True)
            return
    raise AssertionError(f"File Manager did not display: {expected}")


def test_keyboard_shortcuts_are_scoped_to_file_tree(file_manager):
    sequences = {
        shortcut.key().toString()
        for shortcut in file_manager._keyboard_shortcuts
    }

    assert sequences == {
        "Ctrl+C",
        "Ctrl+X",
        "Ctrl+V",
        "Del",
        "F2",
        "F5",
        "Alt+Up",
        "Ctrl+A",
    }


def test_copy_clipboard_pastes_file_into_current_folder(
    file_manager, tmp_path
):
    source = tmp_path / "source.txt"
    source.write_text("copy me", encoding="utf-8")
    destination = tmp_path / "destination"
    destination.mkdir()

    file_manager.refresh()
    select_path(file_manager, source)
    file_manager.copy_to_clipboard()

    assert file_manager._clipboard_operation == "copy"
    assert file_manager._clipboard_paths == [str(source)]

    file_manager.navigate_to_path(str(destination))
    file_manager.paste_from_clipboard()

    copied = destination / "source.txt"
    assert copied.read_text(encoding="utf-8") == "copy me"
    assert source.read_text(encoding="utf-8") == "copy me"
    assert file_manager._clipboard_operation == "copy"


def test_cut_clipboard_moves_file_and_clears_successful_entry(
    file_manager, tmp_path
):
    source = tmp_path / "source.txt"
    source.write_text("move me", encoding="utf-8")
    destination = tmp_path / "destination"
    destination.mkdir()

    file_manager.refresh()
    select_path(file_manager, source)
    file_manager.cut_to_clipboard()

    assert file_manager._clipboard_operation == "move"

    file_manager.navigate_to_path(str(destination))
    file_manager.paste_from_clipboard()

    moved = destination / "source.txt"
    assert moved.read_text(encoding="utf-8") == "move me"
    assert not source.exists()
    assert file_manager._clipboard_paths == []
    assert file_manager._clipboard_operation is None


def test_paste_without_clipboard_does_not_change_files(
    file_manager, tmp_path
):
    source = tmp_path / "keep.txt"
    source.write_text("safe", encoding="utf-8")

    file_manager.paste_from_clipboard()

    assert source.read_text(encoding="utf-8") == "safe"
    assert file_manager._clipboard_paths == []


def test_cut_paste_into_descendant_is_rejected_and_clipboard_preserved(
    file_manager, tmp_path, monkeypatch
):
    from PySide6.QtWidgets import QMessageBox

    monkeypatch.setattr(
        QMessageBox,
        "warning",
        lambda *args, **kwargs: None,
    )
    source_folder = tmp_path / "source-folder"
    source_folder.mkdir()
    (source_folder / "inside.txt").write_text("safe", encoding="utf-8")
    destination = source_folder / "nested"
    destination.mkdir()

    file_manager.navigate_to_path(str(tmp_path))
    select_path(file_manager, source_folder)
    file_manager.cut_to_clipboard()

    file_manager.navigate_to_path(str(destination))
    file_manager.paste_from_clipboard()

    assert source_folder.is_dir()
    assert (source_folder / "inside.txt").is_file()
    assert file_manager._clipboard_paths == [str(source_folder)]
    assert file_manager._clipboard_operation == "move"
