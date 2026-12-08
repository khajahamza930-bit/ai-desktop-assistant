import pytest

from app.services import file_manager_service


@pytest.fixture(autouse=True)
def isolate_file_manager_database(tmp_path, monkeypatch):
    """Keep File Manager tests away from the user's real application database."""
    test_database = (
        tmp_path.parent / f"{tmp_path.name}-file-manager-tests.db"
    )

    monkeypatch.setattr(
        file_manager_service,
        "DEFAULT_DATABASE",
        test_database,
    )
    monkeypatch.setattr(
        file_manager_service,
        "prepare_database",
        lambda: None,
    )
