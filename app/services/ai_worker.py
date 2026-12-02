from PySide6.QtCore import QThread, Signal

from app.services.ai_service import AIService


class AIWorker(QThread):
    response_ready = Signal(str)
    error_occurred = Signal(str)

    def __init__(self, message, history=None, parent=None):
        super().__init__(parent)
        self.message = message
        self.history = [dict(item) for item in (history or [])]

    def run(self):
        assistant = None

        try:
            assistant = AIService()
            reply = assistant.generate_reply(
                self.message,
                history=self.history,
            )
            self.response_ready.emit(reply)

        except Exception as error:
            self.error_occurred.emit(
                f"{type(error).__name__}: {error}"
            )

        finally:
            if assistant is not None:
                try:
                    assistant.close()
                except Exception:
                    pass