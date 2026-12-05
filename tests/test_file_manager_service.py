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