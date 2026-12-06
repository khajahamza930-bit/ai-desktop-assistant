import os

import pytest

from app.services.file_manager_service import FileManagerService


@pytest.fixture
def service():
    return FileManagerService()


def test_list_directory_returns_directories_before_files(service, tmp_path):
    (tmp_path / "z-file.txt").write_text("hello", encoding="utf-8")
    (tmp_path / "a-folder").mkdir()
    (tmp_path / "b-file.txt").write_text("world", encoding="utf-8")

    result = service.list_directory(tmp_path)

    assert result["path"] == str(tmp_path.resolve())
    assert result["parent"] == str(tmp_path.resolve().parent)
    assert [item["name"] for item in result["entries"]] == [
        "a-folder", "b-file.txt", "z-file.txt"
    ]
    assert result["entries"][0]["is_dir"] is True
    assert result["entries"][1]["size"] == 5


def test_list_directory_root_has_no_parent(service, tmp_path):
    result = service.list_directory(tmp_path.anchor)
    assert result["parent"] is None


def test_list_directory_rejects_missing_path(service, tmp_path):
    with pytest.raises(FileNotFoundError):
        service.list_directory(tmp_path / "missing")


def test_list_directory_rejects_file_path(service, tmp_path):
    file_path = tmp_path / "sample.txt"
    file_path.write_text("data", encoding="utf-8")

    with pytest.raises(NotADirectoryError):
        service.list_directory(file_path)


def test_search_files_matches_name_and_extension(service, tmp_path):
    (tmp_path / "notes.txt").write_text("one", encoding="utf-8")
    (tmp_path / "report.pdf").write_text("two", encoding="utf-8")
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / "NOTES-backup.TXT").write_text("three", encoding="utf-8")

    results = service.search_files(tmp_path, ".txt")

    assert {item["name"] for item in results} == {
        "notes.txt", "NOTES-backup.TXT"
    }


def test_search_files_returns_empty_for_blank_query(service, tmp_path):
    assert service.search_files(tmp_path, "   ") == []


def test_search_files_obeys_result_limit(service, tmp_path):
    for index in range(5):
        (tmp_path / f"match-{index}.txt").write_text("x", encoding="utf-8")

    results = service.search_files(tmp_path, "match", max_results=2)
    assert len(results) == 2


def test_open_path_uses_windows_default_application(service, tmp_path, monkeypatch):
    file_path = tmp_path / "open-me.txt"
    file_path.write_text("hello", encoding="utf-8")
    opened = []
    monkeypatch.setattr(os, "startfile", lambda path: opened.append(path), raising=False)

    assert service.open_path(file_path) is True
    assert opened == [str(file_path)]


def test_open_path_rejects_missing_path(service, tmp_path):
    with pytest.raises(FileNotFoundError):
        service.open_path(tmp_path / "missing.txt")

def test_create_folder_creates_new_directory(tmp_path):
    service = FileManagerService()

    created = service.create_folder(tmp_path, "New Folder")

    assert os.path.isdir(created)
    assert os.path.basename(created) == "New Folder"


def test_create_folder_rejects_existing_folder(tmp_path):
    service = FileManagerService()
    (tmp_path / "Existing").mkdir()

    with pytest.raises(FileExistsError):
        service.create_folder(tmp_path, "Existing")


@pytest.mark.parametrize("name", ["", ".", "..", "bad/name", "bad\\name", "bad:name"])
def test_create_folder_rejects_invalid_names(tmp_path, name):
    service = FileManagerService()

    with pytest.raises(ValueError):
        service.create_folder(tmp_path, name)


def test_rename_path_renames_file(tmp_path):
    service = FileManagerService()
    source = tmp_path / "old.txt"
    source.write_text("JARVIS")

    renamed = service.rename_path(source, "new.txt")

    assert renamed == str(tmp_path / "new.txt")
    assert (tmp_path / "new.txt").read_text() == "JARVIS"
    assert not source.exists()


def test_rename_path_rejects_existing_destination(tmp_path):
    service = FileManagerService()
    source = tmp_path / "old.txt"
    destination = tmp_path / "new.txt"
    source.write_text("original")
    destination.write_text("keep")

    with pytest.raises(FileExistsError):
        service.rename_path(source, "new.txt")

    assert source.read_text() == "original"
    assert destination.read_text() == "keep"


def test_copy_path_copies_file(tmp_path):
    service = FileManagerService()
    source = tmp_path / "source.txt"
    destination = tmp_path / "destination"
    source.write_text("JARVIS")
    destination.mkdir()

    copied = service.copy_path(source, destination)

    assert (destination / "source.txt").read_text() == "JARVIS"
    assert source.read_text() == "JARVIS"
    assert copied == str(destination / "source.txt")


def test_copy_path_copies_directory(tmp_path):
    service = FileManagerService()
    source = tmp_path / "source"
    destination = tmp_path / "destination"
    source.mkdir()
    destination.mkdir()
    (source / "inside.txt").write_text("data")

    copied = service.copy_path(source, destination)

    assert (destination / "source" / "inside.txt").read_text() == "data"
    assert source.is_dir()
    assert copied == str(destination / "source")


def test_copy_path_rejects_destination_inside_source(tmp_path):
    service = FileManagerService()
    source = tmp_path / "source"
    destination = source / "nested"
    destination.mkdir(parents=True)

    with pytest.raises(ValueError):
        service.copy_path(source, destination)


def test_copy_path_rejects_existing_destination(tmp_path):
    service = FileManagerService()
    source = tmp_path / "source.txt"
    destination = tmp_path / "destination"
    source.write_text("original")
    destination.mkdir()
    (destination / "source.txt").write_text("keep")

    with pytest.raises(FileExistsError):
        service.copy_path(source, destination)

    assert source.read_text() == "original"
    assert (destination / "source.txt").read_text() == "keep"


def test_move_path_moves_file(tmp_path):
    service = FileManagerService()
    source = tmp_path / "source.txt"
    destination = tmp_path / "destination"
    source.write_text("JARVIS")
    destination.mkdir()

    moved = service.move_path(source, destination)

    assert moved == str(destination / "source.txt")
    assert (destination / "source.txt").read_text() == "JARVIS"
    assert not source.exists()


def test_move_path_moves_directory(tmp_path):
    service = FileManagerService()
    source = tmp_path / "source"
    destination = tmp_path / "destination"
    source.mkdir()
    destination.mkdir()
    (source / "inside.txt").write_text("data")

    moved = service.move_path(source, destination)

    assert moved == str(destination / "source")
    assert (destination / "source" / "inside.txt").read_text() == "data"
    assert not source.exists()


def test_move_path_rejects_destination_inside_source(tmp_path):
    service = FileManagerService()
    source = tmp_path / "source"
    destination = source / "nested"
    destination.mkdir(parents=True)

    with pytest.raises(ValueError):
        service.move_path(source, destination)


def test_delete_path_deletes_file(tmp_path):
    service = FileManagerService()
    target = tmp_path / "delete.txt"
    target.write_text("remove me")

    assert service.delete_path(target) is True
    assert not target.exists()


def test_delete_path_deletes_directory_and_contents(tmp_path):
    service = FileManagerService()
    target = tmp_path / "delete-folder"
    target.mkdir()
    (target / "inside.txt").write_text("remove me")

    assert service.delete_path(target) is True
    assert not target.exists()


def test_delete_path_rejects_filesystem_root():
    service = FileManagerService()
    root = os.path.abspath(os.sep)

    with pytest.raises(ValueError):
        service.delete_path(root)


def test_delete_path_unlinks_symlink_without_deleting_target(tmp_path):
    service = FileManagerService()
    target = tmp_path / "original.txt"
    link = tmp_path / "link.txt"
    target.write_text("keep this")

    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("Symbolic link creation is unavailable.")

    assert service.delete_path(link) is True
    assert not link.is_symlink()
    assert target.read_text() == "keep this"


def test_read_preview_reads_utf8_text(service, tmp_path):
    target = tmp_path / "notes.txt"
    target.write_text("JARVIS preview", encoding="utf-8")

    assert service.read_preview(target) == "JARVIS preview"


def test_read_preview_supports_utf8_bom(service, tmp_path):
    target = tmp_path / "notes.txt"
    target.write_text("\ufeffHello JARVIS", encoding="utf-8")

    assert service.read_preview(target) == "Hello JARVIS"


def test_read_preview_rejects_unsupported_extension(service, tmp_path):
    target = tmp_path / "image.png"
    target.write_bytes(b"not an image")

    with pytest.raises(ValueError, match="not supported"):
        service.read_preview(target)


def test_read_preview_rejects_oversized_file(service, tmp_path):
    target = tmp_path / "large.txt"
    target.write_bytes(b"x" * (service.PREVIEW_MAX_BYTES + 1))

    with pytest.raises(ValueError, match="too large"):
        service.read_preview(target)


def test_read_preview_rejects_binary_content(service, tmp_path):
    target = tmp_path / "binary.txt"
    target.write_bytes(b"hello\x00world")

    with pytest.raises(ValueError, match="binary"):
        service.read_preview(target)


def test_read_preview_rejects_invalid_utf8(service, tmp_path):
    target = tmp_path / "invalid.txt"
    target.write_bytes(b"\xff\xfe\xfa")

    with pytest.raises(ValueError, match="UTF-8"):
        service.read_preview(target)


def test_read_preview_rejects_missing_file(service, tmp_path):
    with pytest.raises(FileNotFoundError):
        service.read_preview(tmp_path / "missing.txt")


def test_get_file_details_returns_file_metadata(service, tmp_path):
    target = tmp_path / "report.txt"
    target.write_text("JARVIS", encoding="utf-8")

    details = service.get_file_details(target)

    assert details["name"] == "report.txt"
    assert details["path"] == str(target)
    assert details["type"] == ".txt"
    assert details["is_dir"] is False
    assert details["is_symlink"] is False
    assert details["size"] == 6
    assert details["modified"] == target.stat().st_mtime


def test_get_file_details_returns_folder_metadata(service, tmp_path):
    target = tmp_path / "Documents"
    target.mkdir()

    details = service.get_file_details(target)

    assert details["name"] == "Documents"
    assert details["type"] == "Folder"
    assert details["is_dir"] is True
    assert details["size"] is None


def test_get_file_details_rejects_missing_path(service, tmp_path):
    with pytest.raises(FileNotFoundError):
        service.get_file_details(tmp_path / "missing")
