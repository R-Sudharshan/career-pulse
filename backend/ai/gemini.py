from dataclasses import dataclass
from urllib.parse import quote

from backend.ai.base import AIError, post_json

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
MAX_OUTPUT_TOKENS = 800


@dataclass(frozen=True)
class Gemini:
    model: str
    key: str

    def complete(self, prompt: str) -> str:
        data = post_json(
            URL.format(model=quote(self.model, safe="")),
            {
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"maxOutputTokens": MAX_OUTPUT_TOKENS},
            },
            {"x-goog-api-key": self.key},
        )
        try:
            text = data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError) as exc:
            raise AIError("Gemini returned no text") from exc
        if not isinstance(text, str) or not text.strip():
            raise AIError("Gemini returned no text")
        return text
