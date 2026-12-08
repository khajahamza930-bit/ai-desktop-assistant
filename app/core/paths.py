import os
import sqlite3
import tempfile

from contextlib import closing
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

LOCAL_APP_DATA = Path(
    os.environ.get(
        "LOCALAPPDATA",
        str(Path.home() / "AppData" / "Local"),
    )
)

APP_DATA_DIR = LOCAL_APP_DATA / "NXT"
DEFAULT_DATABASE = APP_DATA_DIR / "jarvis.db"


def prepare_database():
    """Create the NXT data directory and safely migrate the legacy database."""
    APP_DATA_DIR.mkdir(parents=True, exist_ok=True)

    if DEFAULT_DATABASE.exists():
        return DEFAULT_DATABASE

    legacy_database = PROJECT_ROOT / "data" / "jarvis.db"

    if not legacy_database.is_file():
        return DEFAULT_DATABASE

    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            prefix=".jarvis-migration-",
            suffix=".tmp",
            dir=APP_DATA_DIR,
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)

        source_uri = legacy_database.resolve().as_uri() + "?mode=ro"

        # Explicitly close both connections before replacing the temporary file.
        with closing(sqlite3.connect(source_uri, uri=True)) as source:
            with closing(sqlite3.connect(str(temporary_path))) as destination:
                source.backup(destination)

                result = destination.execute(
                    "PRAGMA integrity_check"
                ).fetchone()

                if not result or result[0] != "ok":
                    raise RuntimeError(
                        "The existing database failed its integrity check."
                    )

        # Do not replace a database that appeared during migration.
        if not DEFAULT_DATABASE.exists():
            os.replace(temporary_path, DEFAULT_DATABASE)
            temporary_path = None

    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()

    return DEFAULT_DATABASE
