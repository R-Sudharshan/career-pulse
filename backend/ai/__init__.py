from backend.ai.anthropic import Anthropic
from backend.ai.base import AIError, Provider
from backend.ai.gemini import Gemini
from backend.ai.ollama import Ollama
from backend.ai.openai import OpenAI


def provider_for(name: str, model: str, key: str | None = None) -> Provider:
    if name == "ollama":
        return Ollama(model)
    if not key:
        raise AIError("AI provider key is not configured")
    if name == "openai":
        return OpenAI(model, key)
    if name == "gemini":
        return Gemini(model, key)
    if name == "anthropic":
        return Anthropic(model, key)
    raise AIError("Unsupported AI provider")
