from datetime import UTC, datetime

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.ai.keys import decrypt_key
from backend.main import app
from backend.models import AISettings, Job, Match, Source

ALICE = {"Authorization": "Bearer alice"}
BOB = {"Authorization": "Bearer bob"}


def seed_match(engine) -> None:
    with Session(engine) as db:
        source = Source(
            url="https://jobs.lever.co/acme", ats="lever", identifier="acme"
        )
        db.add(source)
        db.flush()
        job = Job(
            source_id=source.id,
            posting_id="1",
            title="Engineer",
            location="Remote",
            apply_url="https://jobs.lever.co/acme/1",
            description="Build things",
            content_hash="hash",
            last_seen_at=datetime.now(UTC),
            status="active",
        )
        db.add(job)
        db.flush()
        db.add(
            Match(
                user_id=1,
                job_id=job.id,
                total=80,
                dimensions={},
                explanation={},
                salary_state="unavailable",
                disqualified=False,
                ai={"summary": "Old insight"},
                ai_hash="hash",
                ai_attempted_at=datetime.now(UTC),
            )
        )
        db.commit()


def test_settings_are_encrypted_scoped_and_deletable(engine, monkeypatch):
    key = Fernet.generate_key().decode()
    monkeypatch.setenv("FERNET_KEY", key)
    alice = TestClient(app, headers=ALICE)
    bob = TestClient(app, headers=BOB)
    assert TestClient(app).get("/ai/settings").status_code == 401
    assert alice.get("/ai/settings").json() == {
        "provider": "openai",
        "model": "",
        "enabled": False,
        "consent": False,
        "has_key": False,
    }
    response = alice.put(
        "/ai/settings",
        json={
            "provider": "openai",
            "model": "test-model",
            "enabled": True,
            "consent": True,
            "api_key": "secret-key",
        },
    )
    assert response.status_code == 200
    assert response.json()["has_key"] is True
    assert "secret-key" not in response.text
    with Session(engine) as db:
        row = db.get(AISettings, 1)
        assert row and row.encrypted_key != "secret-key"
        assert decrypt_key(row.encrypted_key) == "secret-key"
    assert bob.get("/ai/settings").json()["has_key"] is False
    alice.put(
        "/ai/settings",
        json={
            "provider": "openai",
            "model": "next-model",
            "enabled": True,
            "consent": True,
        },
    ).raise_for_status()
    with Session(engine) as db:
        assert decrypt_key(db.get(AISettings, 1).encrypted_key) == "secret-key"
    assert alice.delete("/ai/settings").status_code == 204
    assert alice.get("/ai/settings").json()["has_key"] is False


def test_settings_require_consent_key_and_cipher(engine, monkeypatch):
    monkeypatch.setenv("FERNET_KEY", Fernet.generate_key().decode())
    alice = TestClient(app, headers=ALICE)
    assert (
        alice.put(
            "/ai/settings",
            json={
                "provider": "openai",
                "model": "test",
                "enabled": True,
                "consent": False,
                "api_key": "secret",
            },
        ).status_code
        == 422
    )
    assert (
        alice.put(
            "/ai/settings",
            json={
                "provider": "openai",
                "model": "test",
                "enabled": True,
                "consent": True,
            },
        ).status_code
        == 422
    )
    monkeypatch.delenv("FERNET_KEY")
    assert (
        alice.put(
            "/ai/settings",
            json={
                "provider": "openai",
                "model": "test",
                "enabled": False,
                "consent": False,
                "api_key": "secret",
            },
        ).status_code
        == 503
    )
    response = alice.put(
        "/ai/settings",
        json={
            "provider": "ollama",
            "model": "test",
            "enabled": True,
            "consent": True,
            "api_key": "ignored",
        },
    )
    assert response.status_code == 200
    assert response.json()["has_key"] is False


def test_validation_errors_do_not_echo_api_keys(engine):
    alice = TestClient(app, headers=ALICE)
    secret = "do-not-echo-this-key"
    for body in (
        {"provider": "openai", "model": "", "api_key": secret},
        {"provider": "openai", "model": "test", "api_key": "x" * 2001},
    ):
        response = alice.put("/ai/settings", json=body)
        assert response.status_code == 422
        assert body["api_key"] not in response.text


def test_saving_settings_invalidates_ai(engine, monkeypatch):
    monkeypatch.setenv("FERNET_KEY", Fernet.generate_key().decode())
    seed_match(engine)
    alice = TestClient(app, headers=ALICE)
    alice.put(
        "/ai/settings",
        json={"provider": "ollama", "model": "test", "enabled": False},
    ).raise_for_status()
    with Session(engine) as db:
        match = db.get(Match, (1, 1))
        assert match.ai is None
        assert match.ai_hash is None and match.ai_attempted_at is None
