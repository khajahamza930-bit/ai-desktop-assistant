from threading import Event

from PySide6.QtCore import QThread, Signal

from app.services.ai_service import AIService


class AIWorker(QThread):
    response_ready = Signal(str)
    error_occurred = Signal(str)
    cancelled = Signal()

    def __init__(self, message, history=None, parent=None):
        super().__init__(parent)
        self.message = message
        self.history = [dict(item) for item in (history or [])]
        self._cancel_event = Event()

    def cancel(self):
        self._cancel_event.set()

    def run(self):
        assistant = None

        try:
            assistant = AIService()
            reply = assistant.generate_reply(
                self.message,
                history=self.history,
                cancellation_event=self._cancel_event,
            )

            if self._cancel_event.is_set():
                self.cancelled.emit()
            elif reply:
                self.response_ready.emit(reply)

        except Exception as error:
            if self._cancel_event.is_set():
                self.cancelled.emit()
            else:
                self.error_occurred.emit(
                    f"{type(error).__name__}: {error}"
                )

        finally:
            if assistant is not None:
                try:
                    assistant.close()
                except Exception:
                    pass
