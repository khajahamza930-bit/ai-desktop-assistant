import pytest

from keyring.errors import PasswordDeleteError

from app.services import credential_service


class WinVaultKeyring:
    __module__ = "keyring.backends.Windows"
    priority = 5


class OtherKeyring:
    __module__ = "keyring.backends.fail"
    priority = 1


def configure_fake_vault(monkeypatch):
    storage = {}

    monkeypatch.setattr(
        credential_service.keyring,
        "get_keyring",
        lambda: WinVaultKeyring(),
    )
    monkeypatch.setattr(
        credential_service.keyring,
        "get_password",
        lambda service, username: storage.get((service, username)),
    )
    monkeypatch.setattr(
        credential_service.keyring,
        "set_password",
        lambda service, username, password: storage.__setitem__(
            (service, username), password
        ),
    )

    def delete_password(service, username):
        key = (service, username)
        if key not in storage:
            raise PasswordDeleteError("Credential not found")
        del storage[key]

    monkeypatch.setattr(
        credential_service.keyring,
        "delete_password",
        delete_password,
    )

    return storage


def test_save_and_retrieve_api_key(monkeypatch):
    storage = configure_fake_vault(monkeypatch)

    credential_service.save_api_key(" test-key ")

    assert credential_service.get_saved_api_key() == "test-key"
    assert len(storage) == 1


def test_delete_saved_api_key(monkeypatch):
    configure_fake_vault(monkeypatch)
    credential_service.save_api_key("test-key")

    credential_service.delete_saved_api_key()

    assert credential_service.get_saved_api_key() is None


def test_delete_missing_api_key_is_safe(monkeypatch):
    configure_fake_vault(monkeypatch)

    credential_service.delete_saved_api_key()

    assert credential_service.get_saved_api_key() is None


def test_empty_api_key_is_rejected(monkeypatch):
    configure_fake_vault(monkeypatch)

    with pytest.raises(ValueError):
        credential_service.save_api_key("   ")


def test_non_windows_backend_is_rejected(monkeypatch):
    monkeypatch.setattr(
        credential_service.keyring,
        "get_keyring",
        lambda: OtherKeyring(),
    )

    with pytest.raises(RuntimeError, match="Windows Credential Manager"):
        credential_service.get_saved_api_key()
