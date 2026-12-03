import subprocess
from pathlib import Path


class ApplicationService:
    APPLICATIONS = {
        "notepad": {
            "name": "Notepad",
            "path": Path(r"C:\\WINDOWS\\System32\\notepad.exe"),
        },
        "calculator": {
            "name": "Calculator",
            "path": Path(r"C:\\WINDOWS\\System32\\calc.exe"),
        },
        "explorer": {
            "name": "File Explorer",
            "path": Path(r"C:\\WINDOWS\\explorer.exe"),
        },
        "vscode": {
            "name": "Visual Studio Code",
            "path": Path(
                r"C:\\Users\\khaja\\AppData\\Local\\Programs"
                r"\\Microsoft VS Code\\Code.exe"
            ),
        },
    }

    def __init__(self, process_factory=subprocess.Popen):
        self._process_factory = process_factory

    def launch(self, application_id):
        if not isinstance(application_id, str):
            return {
                "success": False,
                "error": "unknown_application",
                "message": "Unknown application.",
            }

        application = self.APPLICATIONS.get(application_id)

        if application is None:
            return {
                "success": False,
                "error": "unknown_application",
                "message": "This application is not allowed.",
            }

        executable = application["path"]

        if not executable.is_file():
            return {
                "success": False,
                "error": "application_not_found",
                "message": f"{application['name']} could not be found.",
            }

        try:
            self._process_factory([str(executable)], shell=False)
        except OSError:
            return {
                "success": False,
                "error": "launch_failed",
                "message": f"Could not launch {application['name']}.",
            }

        return {
            "success": True,
            "error": None,
            "application": application_id,
            "display_name": application["name"],
            "message": f"Launching {application['name']}.",
        }
