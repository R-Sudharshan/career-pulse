from unittest.mock import Mock

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.ai.analysis import ResumeFields
from backend.ai.base import AIError
from backend.main import app
from backend.matching.profile import Skill
from backend.models import AISettings, Resume
from backend.routes import ai as ai_routes

ALICE = {"Authorization": "Bearer alice"}
BOB = {"Authorization": "Bearer bob"}


def enable_ai(engine) -> None:
    with Session(engine) as db:
        db.add(
            AISettings(
                user_id=1,
                provider="ollama",
                model="test",
                enabled=True,
                consent=True,
            )
        )
        db.commit()


def test_resume_requires_ai_and_consent(engine, monkeypatch):
    alice = TestClient(app, headers=ALICE)
    files = {"file": ("resume.txt", b"Experienced engineer", "text/plain")}
    assert (
        alice.post("/ai/resume", files=files, data={"consent": "true"}).status_code
        == 409
    )
    enable_ai(engine)
    parse = Mock()
    monkeypatch.setattr(ai_routes, "resume_fields", parse)
    assert (
        alice.post("/ai/resume", files=files, data={"consent": "false"}).status_code
        == 422
    )
    parse.assert_not_called()


def test_text_resume_import_and_deletion(engine, monkeypatch):
    enable_ai(engine)
    fields = ResumeFields(
        roles=["Engineer"],
        skills=[Skill(name="Python", proficiency="advanced")],
        years=4,
    )
    parse = Mock(return_value=fields)
    monkeypatch.setattr(ai_routes, "resume_fields", parse)
    alice = TestClient(app, headers=ALICE)
    response = alice.post(
        "/ai/resume",
        files={"file": ("resume.txt", b"Experienced Python engineer", "text/plain")},
        data={"consent": "true"},
    )
    assert response.status_code == 200
    assert response.json()["roles"] == ["Engineer"]
    assert parse.call_args.args[1] == "Experienced Python engineer"
    with Session(engine) as db:
        row = db.get(Resume, 1)
        assert row and row.content == "Experienced Python engineer"
        assert row.created_at is not None
    resume = alice.get("/ai/resume").json()
    assert resume["filename"] == "resume.txt"
    assert resume["created_at"] is not None
    bob = TestClient(app, headers=BOB)
    assert bob.get("/ai/resume").json()["filename"] == ""
    assert alice.delete("/ai/resume").status_code == 204
    assert alice.get("/ai/resume").json()["filename"] == ""


def test_pdf_resume_uses_local_extraction(engine, monkeypatch):
    enable_ai(engine)
    page = Mock()
    page.extract_text.return_value = "PDF engineer"
    reader = Mock()
    reader.pages = [page]
    monkeypatch.setattr(ai_routes, "PdfReader", Mock(return_value=reader))
    parse = Mock(return_value=ResumeFields(roles=["Engineer"]))
    monkeypatch.setattr(ai_routes, "resume_fields", parse)
    alice = TestClient(app, headers=ALICE)
    response = alice.post(
        "/ai/resume",
        files={"file": ("resume.pdf", b"%PDF-1.4", "application/pdf")},
        data={"consent": "true"},
    )
    assert response.status_code == 200
    assert parse.call_args.args[1] == "PDF engineer"
    with Session(engine) as db:
        assert db.get(Resume, 1).content == "PDF engineer"


def test_resume_failures_are_reported_and_not_stored(engine, monkeypatch):
    enable_ai(engine)
    parse = Mock(side_effect=AIError("provider failed"))
    monkeypatch.setattr(ai_routes, "resume_fields", parse)
    alice = TestClient(app, headers=ALICE)
    unsupported = alice.post(
        "/ai/resume",
        files={"file": ("resume.docx", b"data", "application/octet-stream")},
        data={"consent": "true"},
    )
    assert unsupported.status_code == 422
    failed = alice.post(
        "/ai/resume",
        files={"file": ("resume.txt", b"Engineer", "text/plain")},
        data={"consent": "true"},
    )
    assert failed.status_code == 502
    with Session(engine) as db:
        assert db.get(Resume, 1) is None
