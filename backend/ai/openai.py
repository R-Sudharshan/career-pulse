from dataclasses import dataclass

from backend.ai.base import AIError, post_json

URL = "https://api.openai.com/v1/responses"
MAX_OUTPUT_TOKENS = 800


@dataclass(frozen=True)
class OpenAI:
    model: str
    key: str

    def complete(self, prompt: str) -> str:
        data = post_json(
            URL,
            {
                "model": self.model,
                "input": prompt,
                "max_output_tokens": MAX_OUTPUT_TOKENS,
                "store": False,
            },
            {"Authorization": f"Bearer {self.key}"},
        )
        text = data.get("output_text")
        if isinstance(text, str) and text.strip():
            return text
        output = data.get("output")
        if not isinstance(output, list):
            raise AIError("OpenAI returned no text")
        for item in output:
            if not isinstance(item, dict) or item.get("type") != "message":
                continue
            content = item.get("content")
            if not isinstance(content, list):
                continue
            parts = [
                part["text"]
                for part in content
                if isinstance(part, dict)
                and part.get("type") == "output_text"
                and isinstance(part.get("text"), str)
            ]
            if parts:
                return "".join(parts)
        raise AIError("OpenAI returned no text")
