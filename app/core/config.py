import os
from pathlib import Path

from dotenv import load_dotenv

from app.services.credential_service import get_saved_api_key


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip()


def _read_saved_api_key():
    """Read the saved key when Windows Credential Manager is available."""
    try:
        return get_saved_api_key()
    except RuntimeError:
        return None


def get_api_key():
    """Prefer Credential Manager, then use the environment fallback."""
    saved_key = _read_saved_api_key()

    if saved_key and saved_key.strip():
        return saved_key.strip()

    return os.getenv("GROQ_API_KEY", "").strip()


def get_api_key_source():
    """Return a safe description of the active key source."""
    if _read_saved_api_key():
        return "Windows Credential Manager"

    if os.getenv("GROQ_API_KEY", "").strip():
        return "Environment configuration (.env or environment variable)"

    return "Not configured"


def validate_config(api_key=None, model=None):
    api_key = get_api_key() if api_key is None else api_key
    model = GROQ_MODEL if model is None else model

    if not api_key:
        raise ValueError(
            "Groq API key is missing. Add it in NXT Settings."
        )

    if not model:
        raise ValueError("GROQ_MODEL is not configured.")
