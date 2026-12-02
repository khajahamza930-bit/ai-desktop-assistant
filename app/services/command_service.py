import re
import unicodedata


class CommandService:
    APPLICATIONS = {
        "chrome": {
            "name": "Google Chrome",
            "aliases": (
                "google chrome",
                "chrome",
                "गूगल क्रोम",
                "क्रोम",
            ),
        },
        "vscode": {
            "name": "Visual Studio Code",
            "aliases": (
                "visual studio code",
                "vs code",
                "vscode",
                "code editor",
                "वी एस कोड",
            ),
        },
        "notepad": {
            "name": "Notepad",
            "aliases": (
                "notepad",
                "नोटपैड",
            ),
        },
        "calculator": {
            "name": "Calculator",
            "aliases": (
                "calculator",
                "calc",
                "कैलकुलेटर",
            ),
        },
        "explorer": {
            "name": "File Explorer",
            "aliases": (
                "file explorer",
                "explorer",
                "फाइल एक्सप्लोरर",
            ),
        },
    }

    ACTIONS = {
        "open", "launch", "start", "run",
        "खोलो", "खोल", "खोलिए", "खोलना",
        "खोलदो", "चलाओ", "चालू", "शुरू",
        "kholo", "khol", "kholiye", "kholna",
        "kholdo", "khol", "chalao", "chalu",
        "shuru",
    }

    def _normalize(self, text):
        text = text.strip().lower()
        text = re.sub(
            r"^(jarvis|जार्विस)\s*[,;:!?-]*\s*",
            "",
            text,
        )
        text = "".join(
            char
            if char.isspace()
            or unicodedata.category(char)[0] in ("L", "M", "N")
            else " "
            for char in text
        )
        return " ".join(text.split())

    def parse(self, text):
        if not isinstance(text, str) or not text.strip():
            return None

        normalized = self._normalize(text)

        if not normalized:
            return None

        tokens = normalized.split()

        polite_prefixes = (
            ("please",),
            ("can", "you"),
            ("could", "you"),
            ("would", "you"),
            ("कृपया",),
        )

        for prefix in polite_prefixes:
            if tuple(tokens[:len(prefix)]) == prefix:
                tokens = tokens[len(prefix):]
                break

        if not tokens:
            return None

        normalized = " ".join(tokens)

        action_positions = [
            index for index, token in enumerate(tokens)
            if token in self.ACTIONS
        ]

        if not action_positions:
            return None

        for app_id, details in self.APPLICATIONS.items():
            for alias in sorted(
                details["aliases"],
                key=len,
                reverse=True,
            ):
                alias_tokens = alias.lower().split()
                alias_length = len(alias_tokens)

                for index in range(len(tokens) - alias_length + 1):
                    if tokens[index:index + alias_length] != alias_tokens:
                        continue

                    # Require an imperative command:
                    # action first, or application followed immediately
                    # by the action.
                    valid_action = any(
                        action_index == 0
                        or (
                            index == 0
                            and action_index <= alias_length + 1
                        )
                        for action_index in action_positions
                    )

                    if not valid_action:
                        continue

                    return {
                        "intent": "open_application",
                        "application": app_id,
                        "display_name": details["name"],
                    }

        return None