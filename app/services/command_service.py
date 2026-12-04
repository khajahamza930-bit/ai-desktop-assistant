import re
import unicodedata


class CommandService:
    APPLICATIONS = {
        "chrome": {
            "name": "Google Chrome",
            "aliases": (
                "google chrome",
                "chrome",
                "\u0917\u0942\u0917\u0932 \u0915\u094d\u0930\u094b\u092e",
                "\u0915\u094d\u0930\u094b\u092e",
            ),
        },
        "vscode": {
            "name": "Visual Studio Code",
            "aliases": (
                "visual studio code",
                "vs code",
                "vscode",
                "code editor",
                "\u0935\u0940 \u090f\u0938 \u0915\u094b\u0921",
            ),
        },
        "notepad": {
            "name": "Notepad",
            "aliases": (
                "notepad",
                "\u0928\u094b\u091f\u092a\u0948\u0921",
            ),
        },
        "calculator": {
            "name": "Calculator",
            "aliases": (
                "calculator",
                "calc",
                "\u0915\u0948\u0932\u0915\u0941\u0932\u0947\u091f\u0930",
            ),
        },
        "explorer": {
            "name": "File Explorer",
            "aliases": (
                "file explorer",
                "explorer",
                "\u092b\u093e\u0907\u0932 \u090f\u0915\u094d\u0938\u092a\u094d\u0932\u094b\u0930\u0930",
            ),
        },
    }

    ACTIONS = {
        "open", "launch", "start", "run",
        "\u0916\u094b\u0932\u094b", "\u0916\u094b\u0932",
        "\u0916\u094b\u0932\u093f\u090f", "\u0916\u094b\u0932\u0928\u093e",
        "\u0916\u094b\u0932\u0926\u094b", "\u091a\u0932\u093e\u0913",
        "\u091a\u093e\u0932\u0942", "\u0936\u0941\u0930\u0942",
        "kholo", "khol", "kholiye", "kholna",
        "kholdo", "chalao", "chalu", "shuru",
    }

    FILLER_WORDS = {
        "please", "kindly", "can", "could", "would",
        "you", "for", "me", "the", "my",
        "\u0915\u0943\u092a\u092f\u093e",
        "\u091c\u0930\u093e",
    }

    def _normalize(self, text):
        text = text.strip().lower()
        text = re.sub(
            r"^(jarvis|\u091c\u093e\u0930\u094d\u0935\u093f\u0938)\s*[,;:!?-]*\s*",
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

        tokens = self._normalize(text).split()

        if not tokens:
            return None

        matches = []

        for app_id, details in self.APPLICATIONS.items():
            for alias in details["aliases"]:
                alias_tokens = self._normalize(alias).split()
                size = len(alias_tokens)

                for start in range(len(tokens) - size + 1):
                    if tokens[start:start + size] == alias_tokens:
                        matches.append((size, app_id, start, start + size))

        if not matches:
            return None

        longest = max(match[0] for match in matches)
        matches = [match for match in matches if match[0] == longest]

        if len(matches) != 1:
            return None

        _, app_id, start, end = matches[0]

        remaining = tokens[:start] + tokens[end:]

        action_words = [
            token for token in remaining if token in self.ACTIONS
        ]

        if len(action_words) != 1:
            return None

        for token in remaining:
            if token not in self.ACTIONS and token not in self.FILLER_WORDS:
                return None

        details = self.APPLICATIONS[app_id]

        return {
            "intent": "open_application",
            "application": app_id,
            "display_name": details["name"],
        }
