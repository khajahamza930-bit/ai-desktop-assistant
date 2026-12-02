import threading

from PySide6.QtCore import QThread, Signal

from app.services.audio_service import AudioService


class VoiceWorker(QThread):
    listening_started = Signal()
    transcription_ready = Signal(str)
    error_occurred = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._stop_event = threading.Event()

    def stop(self):
        self._stop_event.set()

    def run(self):
        try:
            audio_service = AudioService()

            text = audio_service.listen_until_stopped(
                self._stop_event,
                on_started=self.listening_started.emit,
            )

            self.transcription_ready.emit(text)

        except Exception as error:
            self.error_occurred.emit(
                f"{type(error).__name__}: {error}"
            )