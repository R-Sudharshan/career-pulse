import io
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from pypdf import PdfReader
from pypdf.errors import PdfReadError
from sqlalchemy import delete, update

from backend.ai import provider_for
from backend.ai.analysis import ResumeFields, resume_fields
from backend.ai.base import AIError
from backend.ai.keys import decrypt_key, encrypt_key
from backend.models import AISettings, Match, Resume
from backend.routes.auth import Account, Database

router = APIRouter(prefix="/ai")
Provider = Literal["openai", "gemini", "anthropic", "ollama"]
ModelName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
MAX_RESUME_BYTES = 2 * 1024 * 1024
MAX_RESUME_CHARS = 40_000


class SettingsInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: Provider = "openai"
    model: ModelName
    enabled: bool = False
    consent: bool = False
    api_key: str | None = Field(None, max_length=2000)


class SettingsView(BaseModel):
    provider: str
    model: str
    enabled: bool
    consent: bool
    has_key: bool


class ResumeView(BaseModel):
    filename: str = ""
    created_at: datetime | None = None


@router.get("/settings")
def read_settings(db: Database, user: Account) -> SettingsView:
    row = db.get(AISettings, user.id)
    return SettingsView(
        provider=row.provider if row else "openai",
        model=row.model if row else "",
        enabled=row.enabled if row else False,
        consent=row.consent if row else False,
        has_key=bool(row and row.encrypted_key),
    )


@router.put("/settings")
def save_settings(body: SettingsInput, db: Database, user: Account) -> SettingsView:
    row = db.get(AISettings, user.id, with_for_update=True)
    key = row.encrypted_key if row and row.provider == body.provider else None
    if body.enabled and not body.consent:
        raise HTTPException(422, "Consent is required to enable optional AI")
    if body.api_key is not None and body.provider != "ollama":
        value = body.api_key.strip()
        if value:
            try:
                key = encrypt_key(value)
            except RuntimeError as exc:
                raise HTTPException(
                    503, "Set a valid FERNET_KEY on the backend to save provider keys"
                ) from exc
        else:
            key = None
    if body.provider == "ollama":
        key = None
    if body.enabled and body.provider != "ollama" and not key:
        raise HTTPException(422, "Enter an API key for this AI provider")
    db.merge(
        AISettings(
            user_id=user.id,
            provider=body.provider,
            model=body.model,
            enabled=body.enabled,
            consent=body.consent,
            encrypted_key=key,
        )
    )
    db.execute(
        update(Match)
        .where(Match.user_id == user.id)
        .values(ai=None, ai_hash=None, ai_attempted_at=None)
    )
    db.commit()
    return SettingsView(
        provider=body.provider,
        model=body.model,
        enabled=body.enabled,
        consent=body.consent,
        has_key=bool(key),
    )


@router.delete("/settings", status_code=204)
def delete_settings(db: Database, user: Account) -> Response:
    db.execute(delete(AISettings).where(AISettings.user_id == user.id))
    db.execute(
        update(Match)
        .where(Match.user_id == user.id)
        .values(ai=None, ai_hash=None, ai_attempted_at=None)
    )
    db.commit()
    return Response(status_code=204)


@router.get("/resume")
def read_resume(db: Database, user: Account) -> ResumeView:
    row = db.get(Resume, user.id)
    return (
        ResumeView(filename=row.filename, created_at=row.created_at)
        if row
        else ResumeView()
    )


def extract_text(filename: str, data: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(io.BytesIO(data))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if suffix in {".txt", ".md", ".markdown"}:
        return data.decode("utf-8")
    raise ValueError("Expected a PDF, TXT or Markdown resume")


@router.post("/resume", response_model=ResumeFields)
def import_resume(
    db: Database,
    user: Account,
    file: Annotated[UploadFile, File()],
    consent: Annotated[bool, Form()] = False,
) -> ResumeFields:
    if not consent:
        raise HTTPException(422, "Consent is required to send a resume to AI")
    settings = db.get(AISettings, user.id)
    if not settings or not settings.enabled or not settings.consent:
        raise HTTPException(409, "Enable optional AI before importing a resume")
    try:
        key = decrypt_key(settings.encrypted_key) if settings.encrypted_key else None
        provider = provider_for(settings.provider, settings.model, key)
    except (AIError, RuntimeError, ValueError) as exc:
        raise HTTPException(503, "The configured AI provider is unavailable") from exc
    data = file.file.read(MAX_RESUME_BYTES + 1)
    if len(data) > MAX_RESUME_BYTES:
        raise HTTPException(413, "Resume exceeds the 2 MB limit")
    filename = Path(file.filename or "resume.txt").name[:200]
    try:
        text = extract_text(filename, data)
    except (PdfReadError, OSError, ValueError) as exc:
        raise HTTPException(422, "Could not read this resume") from exc
    if not text.strip():
        raise HTTPException(422, "Resume contains no readable text")
    if len(text) > MAX_RESUME_CHARS:
        raise HTTPException(413, "Resume contains too much text")
    try:
        fields = resume_fields(provider, text)
    except AIError as exc:
        raise HTTPException(502, "AI could not parse this resume") from exc
    db.merge(
        Resume(
            user_id=user.id,
            filename=filename,
            content=text,
            created_at=datetime.now(UTC),
        )
    )
    db.commit()
    return fields


@router.delete("/resume", status_code=204)
def delete_resume(db: Database, user: Account) -> Response:
    db.execute(delete(Resume).where(Resume.user_id == user.id))
    db.commit()
    return Response(status_code=204)
