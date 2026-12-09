from dataclasses import dataclass

from backend.ai.base import AIError, post_json

URL = "https://api.anthropic.com/v1/messages"
VERSION = "2023-06-01"
MAX_OUTPUT_TOKENS = 800


@dataclass(frozen=True)
class Anthropic:
    model: str
    key: str

    def complete(self, prompt: str) -> str:
        data = post_json(
            URL,
            {
                "model": self.model,
                "max_tokens": MAX_OUTPUT_TOKENS,
                "messages": [{"role": "user", "content": prompt}],
            },
            {"x-api-key": self.key, "anthropic-version": VERSION},
        )
        content = data.get("content")
        if not isinstance(content, list):
            raise AIError("Anthropic returned no text")
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text" and isinstance(block.get("text"), str):
                return block["text"]
        raise AIError("Anthropic returned no text")
