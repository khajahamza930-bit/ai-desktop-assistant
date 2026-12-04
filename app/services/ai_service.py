from groq import Groq

from app.core.config import GROQ_API_KEY, GROQ_MODEL, validate_config


class AIService:
    def __init__(self):
        validate_config()
        self.client = Groq(api_key=GROQ_API_KEY)
        self.model = GROQ_MODEL

    def generate_reply(self, message, history=None, cancellation_event=None):
        if not isinstance(message, str) or not message.strip():
            raise ValueError("Message cannot be empty.")

        messages = [
            {
                "role": "system",
                "content": (
                    "You are JARVIS, a helpful and capable desktop AI assistant. "
                    "Be clear, practical, friendly, and honest. "
                    "Never claim to have performed an action on the computer "
                    "unless it has actually been performed."
                ),
            }
        ]

        for item in history or []:
            role = item.get("role")
            content = item.get("text", "")

            if not isinstance(content, str) or not content.strip():
                continue

            if role == "model":
                role = "assistant"

            if role in ("user", "assistant"):
                messages.append({
                    "role": role,
                    "content": content.strip(),
                })

        messages.append({
            "role": "user",
            "content": message.strip(),
        })

        if cancellation_event is not None and cancellation_event.is_set():
            return None

        stream = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_completion_tokens=1024,
            stream=True,
        )

        parts = []

        try:
            for chunk in stream:
                if cancellation_event is not None and cancellation_event.is_set():
                    break

                if not chunk.choices:
                    continue

                content = chunk.choices[0].delta.content
                if content:
                    parts.append(content)
        finally:
            stream.close()

        if cancellation_event is not None and cancellation_event.is_set():
            return None

        reply = "".join(parts)

        if not reply.strip():
            raise RuntimeError("Groq returned an empty response.")

        return reply.strip()

    def close(self):
        self.client.close()