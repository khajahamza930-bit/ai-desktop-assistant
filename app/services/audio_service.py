import json
import queue
from pathlib import Path

import pyttsx3
import sounddevice as sd
from vosk import KaldiRecognizer, Model, SetLogLevel


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL_PATH = (
    PROJECT_ROOT / "models" / "vosk-model-small-en-us-0.15"
)


class AudioService:
    def __init__(self, model_path=None):
        self.model_path = Path(model_path or DEFAULT_MODEL_PATH)

        if not self.model_path.is_dir():
            raise FileNotFoundError(
                f"Vosk model directory not found: {self.model_path}"
            )

        SetLogLevel(-1)
        self.model = Model(str(self.model_path))

    def record_and_transcribe(self, duration=5, sample_rate=16000):
        if not isinstance(duration, (int, float)) or not 1 <= duration <= 30:
            raise ValueError("Recording duration must be between 1 and 30 seconds.")

        if not isinstance(sample_rate, int) or sample_rate <= 0:
            raise ValueError("Sample rate must be a positive integer.")

        try:
            sd.check_input_settings(
                samplerate=sample_rate,
                channels=1,
                dtype="int16",
            )

            recording = sd.rec(
                int(duration * sample_rate),
                samplerate=sample_rate,
                channels=1,
                dtype="int16",
            )
            sd.wait()

        except Exception as error:
            raise RuntimeError(
                f"Microphone recording failed: {error}"
            ) from error

        recognizer = KaldiRecognizer(self.model, sample_rate)
        recognizer.SetWords(False)
        recognizer.AcceptWaveform(recording.tobytes())

        result = json.loads(recognizer.FinalResult())
        return result.get("text", "").strip()

    def listen_until_stopped(
        self,
        stop_event,
        sample_rate=16000,
        on_started=None,
    ):
        if not isinstance(sample_rate, int) or sample_rate <= 0:
            raise ValueError("Sample rate must be a positive integer.")

        audio_queue = queue.Queue(maxsize=32)
        recognizer = KaldiRecognizer(self.model, sample_rate)
        recognizer.SetWords(False)

        def audio_callback(indata, frames, time_info, status):
            try:
                audio_queue.put_nowait(bytes(indata))
            except queue.Full:
                pass

        try:
            with sd.RawInputStream(
                samplerate=sample_rate,
                blocksize=4000,
                channels=1,
                dtype="int16",
                callback=audio_callback,
            ):
                if on_started is not None:
                    on_started()

                while not stop_event.is_set():
                    try:
                        audio_data = audio_queue.get(timeout=0.1)
                    except queue.Empty:
                        continue

                    recognizer.AcceptWaveform(audio_data)

                while True:
                    try:
                        audio_data = audio_queue.get_nowait()
                    except queue.Empty:
                        break

                    recognizer.AcceptWaveform(audio_data)

        except Exception as error:
            raise RuntimeError(
                f"Microphone recording failed: {error}"
            ) from error

        result = json.loads(recognizer.FinalResult())
        return result.get("text", "").strip()

    def speak(self, text):
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Speech text cannot be empty.")

        engine = None

        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", 180)
            engine.say(text.strip())
            engine.runAndWait()

        except Exception as error:
            raise RuntimeError(
                f"Offline speech output failed: {error}"
            ) from error

        finally:
            if engine is not None:
                engine.stop()