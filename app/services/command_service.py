import re
import unicodedata


class CommandService:
    APPLICATIONS = {
        "chrome": {
            "name": "Google Chrome",
            "aliases": (
                "google chrome", "chrome",
                "गूगल क्रोम", "क्रोम",
            ),
        },
        "vscode": {
            "name": "Visual Studio Code",
            "aliases": (
                "visual studio code", "vs code", "vscode",
                "code editor", "वी एस कोड",
            ),
        },
        "notepad": {
            "name": "Notepad",
            "aliases": ("notepad", "नोटपैड"),
        },
        "calculator": {
            "name": "Calculator",
            "aliases": ("calculator", "calc", "कैलकुलेटर"),
        },
        "explorer": {
            "name": "File Explorer",
            "aliases": (
                "file explorer", "explorer",
                "फाइल एक्सप्लोरर",
            ),
        },
    }

    NATURAL_INTENTS = {
        "vscode": (
            "work on code",
            "write code",
            "start coding",
            "do some coding",
            "code something",
        ),
        "notepad": (
            "write something",
            "write a note",
            "take a note",
            "make a note",
            "start writing",
        ),
        "calculator": (
            "do some calculations",
            "perform calculations",
            "need to calculate",
            "make a calculation",
            "solve a calculation",
        ),
        "explorer": (
            "find my files",
            "look for my files",
            "browse my files",
            "manage my files",
            "find my folders",
        ),
        "chrome": (
            "browse the internet",
            "go online",
            "search the web",
            "browse the web",
        ),
    }

    ACTIONS = {
        "open", "launch", "start", "run",
        "खोलो", "खोल", "खोलिए", "खोलना",
        "खोलदो", "चलाओ", "चालू", "शुरू",
        "kholo", "khol", "kholiye", "kholna",
        "kholdo", "chalao", "chalu", "shuru",
    }

    NEGATION_WORDS = {
        "not", "no", "never", "don", "dont",
        "nahi", "nahin", "mat", "नहीं", "मत",
    }

    FILLER_WORDS = {
        "please", "kindly", "can", "could", "would",
        "you", "for", "me", "the", "my",
        "i", "need", "want", "to", "just",
        "let", "s", "hey", "nxt", "jarvis",
        "कृपया", "जरा",
    }

    def _normalize(self, text):
        text = text.strip().lower()
        text = re.sub(
            r"^(nxt|jarvis|जार्विस)\s*[,;:!?-]*\s*",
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

    def _find_natural_intent(self, tokens):
        matches = []

        for app_id, phrases in self.NATURAL_INTENTS.items():
            for phrase in phrases:
                phrase_tokens = self._normalize(phrase).split()
                size = len(phrase_tokens)

                for start in range(len(tokens) - size + 1):
                    if tokens[start:start + size] == phrase_tokens:
                        matches.append((size, app_id))

        if not matches:
            return None

        longest = max(size for size, _ in matches)
        best_matches = {
            app_id
            for size, app_id in matches
            if size == longest
        }

        if len(best_matches) != 1:
            return None

        return next(iter(best_matches))

    def _build_result(self, app_id):
        return {
            "intent": "open_application",
            "application": app_id,
            "display_name": self.APPLICATIONS[app_id]["name"],
        }

    def parse(self, text):
        if not isinstance(text, str) or not text.strip():
            return None

        tokens = self._normalize(text).split()

        if not tokens:
            return None

        natural_app = self._find_natural_intent(tokens)

        if natural_app is not None and any(
            token in self.NEGATION_WORDS for token in tokens
        ):
            return None

        matches = []

        for app_id, details in self.APPLICATIONS.items():
            for alias in details["aliases"]:
                alias_tokens = self._normalize(alias).split()
                size = len(alias_tokens)

                for start in range(len(tokens) - size + 1):
                    if tokens[start:start + size] == alias_tokens:
                        matches.append((size, app_id, start, start + size))

        if matches:
            longest = max(match[0] for match in matches)
            best_matches = [
                match for match in matches if match[0] == longest
            ]

            if len({match[1] for match in best_matches}) != 1:
                return None

            _, app_id, start, end = best_matches[0]
            remaining = tokens[:start] + tokens[end:]

            action_words = [
                token for token in remaining if token in self.ACTIONS
            ]

            if len(action_words) != 1:
                return None

            for token in remaining:
                if token not in self.ACTIONS and token not in self.FILLER_WORDS:
                    return None

            if natural_app is not None and natural_app != app_id:
                return None

            return self._build_result(app_id)

        if natural_app is not None:
            return self._build_result(natural_app)

        return None