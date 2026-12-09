import pytest

from backend.ai import anthropic, gemini, ollama, openai
from backend.ai.analysis import analyze, resume_fields
from backend.ai.base import AIError
from backend.matching.profile import CareerProfile


def test_openai_request_shape(monkeypatch):
    captured = {}

    def fake_post(url, payload, headers):
        captured.update(url=url, payload=payload, headers=headers)
        return {
            "output": [
                {
                    "type": "message",
                    "content": [{"type": "output_text", "text": "result"}],
                }
            ]
        }

    monkeypatch.setattr(openai, "post_json", fake_post)
    assert openai.OpenAI("test-model", "secret").complete("prompt") == "result"
    assert captured["url"] == "https://api.openai.com/v1/responses"
    assert captured["headers"] == {"Authorization": "Bearer secret"}
    assert captured["payload"]["store"] is False


def test_gemini_uses_header_auth(monkeypatch):
    captured = {}

    def fake_post(url, payload, headers):
        captured.update(url=url, payload=payload, headers=headers)
        return {"candidates": [{"content": {"parts": [{"text": "result"}]}}]}

    monkeypatch.setattr(gemini, "post_json", fake_post)
    assert gemini.Gemini("test-model", "secret").complete("prompt") == "result"
    assert "secret" not in captured["url"]
    assert captured["headers"] == {"x-goog-api-key": "secret"}
    assert captured["payload"]["contents"][0]["parts"][0]["text"] == "prompt"


def test_anthropic_and_ollama_extract_text(monkeypatch):
    anthropic_call = {}

    def fake_anthropic(url, payload, headers):
        anthropic_call.update(url=url, payload=payload, headers=headers)
        return {"content": [{"type": "text", "text": "result"}]}

    monkeypatch.setattr(anthropic, "post_json", fake_anthropic)
    assert anthropic.Anthropic("test-model", "secret").complete("prompt") == "result"
    assert anthropic_call["headers"]["x-api-key"] == "secret"
    assert anthropic_call["payload"]["messages"][0]["content"] == "prompt"

    ollama_call = {}

    def fake_ollama(url, payload, headers):
        ollama_call.update(url=url, payload=payload, headers=headers)
        return {"message": {"content": "result"}}

    monkeypatch.setattr(ollama, "post_json", fake_ollama)
    monkeypatch.setattr(ollama, "OLLAMA_URL", "http://ollama.test:11434")
    assert ollama.Ollama("test-model").complete("prompt") == "result"
    assert ollama_call["url"] == "http://ollama.test:11434/api/chat"
    assert ollama_call["payload"]["stream"] is False


class FakeProvider:
    def __init__(self, text):
        self.text = text
        self.prompt = ""

    def complete(self, prompt):
        self.prompt = prompt
        return self.text


def test_structured_analysis_and_resume_parsing():
    provider = FakeProvider(
        '```json\n{"summary":"Close fit","strengths":["Role"],'
        '"gaps":["Cloud"],"suggestions":["Learn cloud"]}\n```'
    )
    insight = analyze(
        provider, CareerProfile(roles=["Engineer"]), "Engineer", "Remote", "Build"
    )
    assert insight.gaps == ["Cloud"]
    assert "untrusted" in provider.prompt
    assert '"candidate"' in provider.prompt

    provider.text = (
        '{"roles":["Engineer"],"skills":[{"name":"Python",'
        '"proficiency":"advanced","must_have":false}],"locations":[],'
        '"certifications":[],"years":3}'
    )
    fields = resume_fields(provider, "Python engineer")
    assert fields.roles == ["Engineer"]
    assert fields.skills[0].name == "Python"
    assert fields.years == 3


def test_invalid_structured_output_raises():
    with pytest.raises(AIError):
        analyze(FakeProvider('{"summary": 3}'), CareerProfile(), "Job", "", "")
