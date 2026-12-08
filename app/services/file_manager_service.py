from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
import os
import shutil
import sqlite3
import string


from app.core.paths import DEFAULT_DATABASE, prepare_database


class FileManagerService:
    """Filesystem browsing, search, and favorite-folder helpers."""

    MAX_SEARCH_RESULTS = 200
    MAX_RECENT_VISITS = 10

    def __init__(self, db_path=None):
        if db_path is None:
            prepare_database()
            self.db_path = DEFAULT_DATABASE
        else:
            self.db_path = Path(db_path)

        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize_favorites()
        self.initialize_recent_visits()


    @contextmanager
    def _connection(self):
        connection = sqlite3.connect(str(self.db_path), timeout=10)

        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize_favorites(self):
        with self._connection() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS file_manager_favorites (
                    path TEXT PRIMARY KEY COLLATE NOCASE,
                    name TEXT NOT NULL,
                    added_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)

    def list_favorites(self):
        with self._connection() as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute("""
                SELECT path, name, added_at
                FROM file_manager_favorites
                ORDER BY name COLLATE NOCASE ASC
            """).fetchall()

        return [dict(row) for row in rows]

    def add_favorite(self, path):
        target = Path(path).expanduser()

        if not target.exists():
            raise FileNotFoundError(f"Folder does not exist: {target}")
        if not target.is_dir():
            raise NotADirectoryError(f"Not a folder: {target}")

        target = target.resolve()

        with self._connection() as connection:
            cursor = connection.execute("""
                INSERT OR IGNORE INTO file_manager_favorites (path, name)
                VALUES (?, ?)
            """, (str(target), target.name or str(target)))

            if cursor.rowcount == 0:
                raise ValueError("This folder is already in Favorites.")

        return str(target)

    def remove_favorite(self, path):
        if not isinstance(path, str) or not path.strip():
            raise ValueError("Invalid favorite folder.")

        with self._connection() as connection:
            cursor = connection.execute(
                "DELETE FROM file_manager_favorites WHERE path = ?",
                (path,),
            )

            if cursor.rowcount == 0:
                raise ValueError("Favorite folder was not found.")

        return True


    def initialize_recent_visits(self):
        with self._connection() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS file_manager_recent_visits (
                    path TEXT PRIMARY KEY COLLATE NOCASE,
                    name TEXT NOT NULL,
                    visited_at TEXT NOT NULL
                )
            """)

    def list_recent_visits(self):
        with self._connection() as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute("""
                SELECT path, name, visited_at
                FROM file_manager_recent_visits
                ORDER BY visited_at DESC
            """).fetchall()

            valid_rows = []
            stale_paths = []

            for row in rows:
                if Path(row["path"]).is_dir():
                    valid_rows.append(dict(row))
                else:
                    stale_paths.append((row["path"],))

            if stale_paths:
                connection.executemany(
                    "DELETE FROM file_manager_recent_visits WHERE path = ?",
                    stale_paths,
                )

        return valid_rows

    def record_recent_visit(self, path):
        target = Path(path).expanduser()

        if not target.exists():
            raise FileNotFoundError(f"Folder does not exist: {target}")
        if not target.is_dir():
            raise NotADirectoryError(f"Not a folder: {target}")

        target = target.resolve()
        visited_at = datetime.now().isoformat(timespec="microseconds")

        with self._connection() as connection:
            connection.execute("""
                INSERT INTO file_manager_recent_visits (path, name, visited_at)
                VALUES (?, ?, ?)
                ON CONFLICT(path) DO UPDATE SET
                    name = excluded.name,
                    visited_at = excluded.visited_at
            """, (str(target), target.name or str(target), visited_at))

            connection.execute("""
                DELETE FROM file_manager_recent_visits
                WHERE path NOT IN (
                    SELECT path
                    FROM file_manager_recent_visits
                    ORDER BY visited_at DESC
                    LIMIT ?
                )
            """, (self.MAX_RECENT_VISITS,))

        return str(target)

    def get_drives(self):
        if os.name == "nt":
            return [
                f"{letter}:\\"
                for letter in string.ascii_uppercase
                if os.path.exists(f"{letter}:\\")
            ]
        return [Path.home().anchor or "/"]

    def list_directory(self, directory):
        target = Path(directory).expanduser()
        if not target.exists():
            raise FileNotFoundError(f"Location does not exist: {target}")
        if not target.is_dir():
            raise NotADirectoryError(f"Not a directory: {target}")

        target = target.resolve()
        entries = []

        with os.scandir(target) as iterator:
            for item in iterator:
                try:
                    is_directory = item.is_dir(follow_symlinks=False)
                    stat = item.stat(follow_symlinks=False)
                except OSError:
                    continue

                entries.append({
                    "name": item.name,
                    "path": item.path,
                    "is_dir": is_directory,
                    "size": None if is_directory else stat.st_size,
                    "modified": stat.st_mtime,
                })

        entries.sort(key=lambda entry: (not entry["is_dir"], entry["name"].casefold()))
        parent = str(target.parent) if target.parent != target else None

        return {
            "path": str(target),
            "parent": parent,
            "entries": entries,
        }

    def search_files(self, directory, query, max_results=None, cancel_check=None):
        target = Path(directory).expanduser()
        if not target.exists():
            raise FileNotFoundError(f"Location does not exist: {target}")
        if not target.is_dir():
            raise NotADirectoryError(f"Not a directory: {target}")

        query = str(query).strip().casefold()
        if not query:
            return []

        limit = self.MAX_SEARCH_RESULTS if max_results is None else max_results
        limit = max(1, min(int(limit), self.MAX_SEARCH_RESULTS))
        results = []

        def ignore_walk_error(_error):
            return None

        for current, directories, filenames in os.walk(
            target, topdown=True, onerror=ignore_walk_error, followlinks=False
        ):
            if cancel_check and cancel_check():
                return results

            directories[:] = [
                name for name in directories
                if not os.path.islink(os.path.join(current, name))
            ]

            for filename in filenames:
                if cancel_check and cancel_check():
                    return results

                if query not in filename.casefold():
                    continue

                full_path = os.path.join(current, filename)
                try:
                    stat = os.stat(full_path, follow_symlinks=False)
                except OSError:
                    continue

                results.append({
                    "name": filename,
                    "path": full_path,
                    "is_dir": False,
                    "size": stat.st_size,
                    "modified": stat.st_mtime,
                })

                if len(results) >= limit:
                    return results

        return results

    @staticmethod
    def _existing_path(path):
        target = Path(path).expanduser()

        if not target.exists() and not target.is_symlink():
            raise FileNotFoundError(f"Path does not exist: {target}")

        return target.resolve() if not target.is_symlink() else target

    @staticmethod
    def _is_root(path):
        return path.resolve() == Path(path.anchor).resolve()

    @staticmethod
    def _validate_name(name):
        name = str(name).strip()

        if not name or name in {".", ".."}:
            raise ValueError("Enter a valid name.")

        if name != Path(name).name or "/" in name or "\\" in name:
            raise ValueError("A name cannot contain a folder path.")

        if any(character in name for character in '<>:"/\\|?*'):
            raise ValueError("The name contains invalid characters.")

        if name.endswith(".") or name.endswith(" "):
            raise ValueError("Names cannot end with a dot or space.")

        is_reserved = getattr(os.path, "isreserved", None)
        if is_reserved and is_reserved(name):
            raise ValueError("This name is reserved by the operating system.")
        if not is_reserved and Path(name).is_reserved():
            raise ValueError("This name is reserved by the operating system.")

        return name

    @staticmethod
    def _validate_destination(source, destination):
        if not destination.exists() or not destination.is_dir():
            raise NotADirectoryError(
                f"Destination folder does not exist: {destination}"
            )

        if source.is_dir():
            try:
                destination.resolve().relative_to(source.resolve())
            except ValueError:
                pass
            else:
                raise ValueError(
                    "A folder cannot be copied or moved into itself."
                )

    @staticmethod
    def _check_new_path(target):
        if target.exists() or target.is_symlink():
            raise FileExistsError(f"Destination already exists: {target}")

    def create_folder(self, parent, name):
        parent_path = self._existing_path(parent)

        if not parent_path.is_dir():
            raise NotADirectoryError(f"Not a directory: {parent_path}")

        folder_name = self._validate_name(name)
        target = parent_path / folder_name
        self._check_new_path(target)

        target.mkdir()
        return str(target)

    def rename_path(self, path, new_name):
        source = self._existing_path(path)

        if self._is_root(source):
            raise ValueError("A filesystem root cannot be renamed.")

        name = self._validate_name(new_name)
        target = source.parent / name

        if target == source:
            return str(source)

        self._check_new_path(target)
        source.rename(target)
        return str(target)

    def copy_path(self, path, destination_directory, new_name=None):
        source = self._existing_path(path)

        if self._is_root(source):
            raise ValueError("A filesystem root cannot be copied.")

        if source.is_symlink():
            raise ValueError("Symbolic links cannot be copied.")

        destination = self._existing_path(destination_directory)
        self._validate_destination(source, destination)

        name = self._validate_name(new_name or source.name)
        target = destination / name
        self._check_new_path(target)

        if source.is_dir():
            shutil.copytree(source, target, symlinks=True)
        else:
            shutil.copy2(source, target)

        return str(target)

    def move_path(self, path, destination_directory, new_name=None):
        source = self._existing_path(path)

        if self._is_root(source):
            raise ValueError("A filesystem root cannot be moved.")

        if source.is_symlink():
            raise ValueError("Symbolic links cannot be moved.")

        destination = self._existing_path(destination_directory)
        self._validate_destination(source, destination)

        name = self._validate_name(new_name or source.name)
        target = destination / name
        self._check_new_path(target)

        shutil.move(str(source), str(target))
        return str(target)

    def delete_path(self, path):
        target = self._existing_path(path)

        if self._is_root(target):
            raise ValueError("A filesystem root cannot be deleted.")

        if target.is_symlink():
            target.unlink()
        elif target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()

        return True

    PREVIEW_MAX_BYTES = 256 * 1024
    PREVIEW_EXTENSIONS = {
        ".txt", ".py", ".json", ".md", ".csv", ".log",
        ".xml", ".yaml", ".yml", ".ini", ".cfg", ".html",
        ".css", ".js", ".ts", ".sql", ".toml"
    }

    def read_preview(self, path):
        target = Path(path).expanduser()

        if target.is_symlink():
            raise ValueError("Symbolic links cannot be previewed.")

        if not target.exists():
            raise FileNotFoundError(f"File does not exist: {target}")

        if not target.is_file():
            raise ValueError("Only files can be previewed.")

        if target.suffix.lower() not in self.PREVIEW_EXTENSIONS:
            raise ValueError("Preview is not supported for this file type.")

        if target.stat().st_size > self.PREVIEW_MAX_BYTES:
            raise ValueError(
                "This file is too large to preview. "
                "The maximum preview size is 256 KB."
            )

        content = target.read_bytes()

        if b"\x00" in content:
            raise ValueError("This file appears to contain binary data.")

        try:
            return content.decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise ValueError(
                "This file is not valid UTF-8 text and cannot be previewed."
            ) from error

    def get_file_details(self, path):
        target = Path(path).expanduser()

        if not target.exists() and not target.is_symlink():
            raise FileNotFoundError(f"Path does not exist: {target}")

        stat = target.lstat()
        is_symlink = target.is_symlink()
        is_directory = target.is_dir() and not is_symlink

        if is_symlink:
            item_type = "Symbolic link"
        elif is_directory:
            item_type = "Folder"
        else:
            item_type = target.suffix.lower() or "File"

        return {
            "name": target.name or str(target),
            "path": str(target),
            "type": item_type,
            "is_dir": is_directory,
            "is_symlink": is_symlink,
            "size": None if is_directory else stat.st_size,
            "modified": stat.st_mtime,
        }

    def open_path(self, path):
        target = Path(path).expanduser()
        if not target.exists():
            raise FileNotFoundError(f"Path does not exist: {target}")
        if not hasattr(os, "startfile"):
            raise OSError("Opening paths through Windows is only supported on Windows.")
        os.startfile(str(target))
        return True
