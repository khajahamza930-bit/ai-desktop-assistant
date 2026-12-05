from pathlib import Path
import os
import string


class FileManagerService:
    """Read-only filesystem browsing and search helpers for JARVIS."""

    MAX_SEARCH_RESULTS = 200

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

    def open_path(self, path):
        target = Path(path).expanduser()
        if not target.exists():
            raise FileNotFoundError(f"Path does not exist: {target}")
        if not hasattr(os, "startfile"):
            raise OSError("Opening paths through Windows is only supported on Windows.")
        os.startfile(str(target))
        return True