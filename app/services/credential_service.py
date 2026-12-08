import keyring
from keyring.errors import PasswordDeleteError


SERVICE_NAME = "NXT AI Desktop Assistant"
USERNAME = "groq_api_key"


def _require_windows_vault():
    """Require Windows Credential Manager; never fall back to plaintext."""
    backend = keyring.get_keyring()
    backend_type = type(backend)

    if (
        backend_type.__module__ != "keyring.backends.Windows"
        or backend_type.__name__ != "WinVaultKeyring"
    ):
        raise RuntimeError(
            "Windows Credential Manager is unavailable. "
            "Your API key was not saved."
        )

    return backend


def get_saved_api_key():
    _require_windows_vault()
    return keyring.get_password(SERVICE_NAME, USERNAME)


def save_api_key(api_key):
    if not isinstance(api_key, str) or not api_key.strip():
        raise ValueError("Enter a valid, non-empty API key.")

    _require_windows_vault()
    keyring.set_password(SERVICE_NAME, USERNAME, api_key.strip())


def delete_saved_api_key():
    _require_windows_vault()

    try:
        keyring.delete_password(SERVICE_NAME, USERNAME)
    except PasswordDeleteError:
        pass
