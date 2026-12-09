import json
from http.client import HTTPConnection, HTTPException, HTTPSConnection
from typing import Protocol
from urllib.parse import urlsplit

TIMEOUT = 30
MAX_RESPONSE = 1024 * 1024


class AIError(RuntimeError):
    pass


class Provider(Protocol):
    def complete(self, prompt: str) -> str: ...


def post_json(url: str, payload: dict, headers: dict[str, str]) -> dict:
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise AIError("Invalid AI provider endpoint")
    path = parts.path or "/"
    if parts.query:
        path = f"{path}?{parts.query}"
    connection = (HTTPSConnection if parts.scheme == "https" else HTTPConnection)(
        parts.hostname, parts.port, timeout=TIMEOUT
    )
    try:
        connection.request(
            "POST",
            path,
            json.dumps(payload),
            {"Content-Type": "application/json", **headers},
        )
        response = connection.getresponse()
        body = response.read(MAX_RESPONSE + 1)
        if response.status != 200:
            raise AIError("AI provider request failed")
        if len(body) > MAX_RESPONSE:
            raise AIError("AI provider response is too large")
        data = json.loads(body)
        if not isinstance(data, dict):
            raise AIError("AI provider response is invalid")
        return data
    except AIError:
        raise
    except (OSError, HTTPException, ValueError) as exc:
        raise AIError("AI provider request failed") from exc
    finally:
        connection.close()
