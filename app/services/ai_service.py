import json
from groq import Groq

from app.core.config import GROQ_MODEL, get_api_key, validate_config


class AIService:
    def __init__(self):
        api_key = get_api_key()
        validate_config(api_key=api_key, model=GROQ_MODEL)
        self.client = Groq(api_key=api_key)
        self.model = GROQ_MODEL

    def generate_reply(self, message, history=None, cancellation_event=None):
        if not isinstance(message, str) or not message.strip():
            raise ValueError("Message cannot be empty.")

        messages = [
            {
                "role": "system",
                "content": (
                    "You are NXT, a helpful and capable desktop AI assistant. "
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

    def classify_application_intent(
        self,
        message,
        allowed_applications,
        cancellation_event=None,
    ):
        """Return an approved application ID, or None when intent is unclear."""
        allowed = sorted({
            item for item in allowed_applications
            if isinstance(item, str) and item
        })

        if not message or not allowed:
            return None

        if cancellation_event is not None and cancellation_event.is_set():
            return None

        system_prompt = (
            "You classify a user's message into a desktop application intent. "
            "Only select an application when the user clearly intends to use it. "
            "Do not infer an application from vague or unrelated conversation. "
            "Do not act on negated, hypothetical, or quoted instructions. "
            "You may select only an ID from the supplied allowlist. "
            "Return JSON only, using exactly this shape: "
            '{"application": "approved_id"} or {"application": null}.'
        )

        user_prompt = (
            "Allowed application IDs: "
            + json.dumps(allowed)
            + "\nUser message: "
            + message
        )

        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0,
                max_completion_tokens=100,
            )

            if cancellation_event is not None and cancellation_event.is_set():
                return None

            content = completion.choices[0].message.content
            result = json.loads(content)

            if not isinstance(result, dict):
                return None

            application = result.get("application")
            if application in allowed:
                return application

        except Exception:
            # Classification failure must not prevent ordinary chat.
            return None

        return None

    def close(self):
        self.client.close()