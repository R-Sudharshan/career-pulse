from dataclasses import dataclass

from backend.ai.base import AIError, post_json
from backend.config import OLLAMA_URL


@dataclass(frozen=True)
class Ollama:
    model: str

    def complete(self, prompt: str) -> str:
        data = post_json(
            f"{OLLAMA_URL.rstrip('/')}/api/chat",
            {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "format": "json",
            },
            {},
        )
        message = data.get("message")
        if not isinstance(message, dict):
            raise AIError("Ollama returned no text")
        text = message.get("content")
        if not isinstance(text, str) or not text.strip():
            raise AIError("Ollama returned no text")
        return text
