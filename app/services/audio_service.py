import json
from pathlib import Path

import sounddevice as sd
import pyttsx3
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