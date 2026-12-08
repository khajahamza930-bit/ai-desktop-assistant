import sqlite3

from app.core import paths


def test_prepare_database_migrates_legacy_database(tmp_path, monkeypatch):
    project_root = tmp_path / "project"
    legacy_directory = project_root / "data"
    legacy_directory.mkdir(parents=True)

    legacy_database = legacy_directory / "jarvis.db"

    with sqlite3.connect(legacy_database) as connection:
        connection.execute(
            "CREATE TABLE migration_check (value TEXT NOT NULL)"
        )
        connection.execute(
            "INSERT INTO migration_check (value) VALUES (?)",
            ("preserved data",),
        )

    app_data = tmp_path / "local_app_data" / "NXT"
    destination = app_data / "jarvis.db"

    monkeypatch.setattr(paths, "PROJECT_ROOT", project_root)
    monkeypatch.setattr(paths, "APP_DATA_DIR", app_data)
    monkeypatch.setattr(paths, "DEFAULT_DATABASE", destination)

    result = paths.prepare_database()

    assert result == destination
    assert destination.is_file()
    assert legacy_database.is_file()

    with sqlite3.connect(destination) as connection:
        value = connection.execute(
            "SELECT value FROM migration_check"
        ).fetchone()[0]

    assert value == "preserved data"


def test_prepare_database_does_not_overwrite_existing_database(
    tmp_path,
    monkeypatch,
):
    project_root = tmp_path / "project"
    legacy_directory = project_root / "data"
    legacy_directory.mkdir(parents=True)

    legacy_database = legacy_directory / "jarvis.db"

    with sqlite3.connect(legacy_database) as connection:
        connection.execute("CREATE TABLE legacy_data (value TEXT)")
        connection.execute(
            "INSERT INTO legacy_data (value) VALUES (?)",
            ("old data",),
        )

    app_data = tmp_path / "local_app_data" / "NXT"
    app_data.mkdir(parents=True)
    destination = app_data / "jarvis.db"

    with sqlite3.connect(destination) as connection:
        connection.execute("CREATE TABLE existing_data (value TEXT)")
        connection.execute(
            "INSERT INTO existing_data (value) VALUES (?)",
            ("new data",),
        )

    monkeypatch.setattr(paths, "PROJECT_ROOT", project_root)
    monkeypatch.setattr(paths, "APP_DATA_DIR", app_data)
    monkeypatch.setattr(paths, "DEFAULT_DATABASE", destination)

    paths.prepare_database()

    with sqlite3.connect(destination) as connection:
        value = connection.execute(
            "SELECT value FROM existing_data"
        ).fetchone()[0]

    assert value == "new data"


def test_prepare_database_creates_directory_without_legacy_database(
    tmp_path,
    monkeypatch,
):
    project_root = tmp_path / "project"
    project_root.mkdir()

    app_data = tmp_path / "local_app_data" / "NXT"
    destination = app_data / "jarvis.db"

    monkeypatch.setattr(paths, "PROJECT_ROOT", project_root)
    monkeypatch.setattr(paths, "APP_DATA_DIR", app_data)
    monkeypatch.setattr(paths, "DEFAULT_DATABASE", destination)

    result = paths.prepare_database()

    assert result == destination
    assert app_data.is_dir()
    assert not destination.exists()
