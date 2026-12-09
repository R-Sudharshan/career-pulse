import logging
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from backend.ai import provider_for
from backend.ai.analysis import analyze
from backend.ai.base import AIError
from backend.ai.keys import decrypt_key
from backend.matching.profile import CareerProfile
from backend.models import AISettings, Job, Match, Profile, Subscription, engine

log = logging.getLogger(__name__)

MIN_SCORE = 70
BATCH = 20
PER_USER = 2
RETRY = timedelta(hours=24)


@dataclass(frozen=True)
class Candidate:
    user_id: int
    job_id: int
    content_hash: str
    title: str
    location: str
    description: str
    preferences: dict


def candidates(now: datetime) -> list[Candidate]:
    cutoff = now - RETRY
    query = (
        select(
            Match.user_id,
            Match.job_id,
            Job.content_hash,
            Job.title,
            Job.location,
            Job.description,
            Profile.preferences,
        )
        .select_from(Match)
        .join(Job, Job.id == Match.job_id)
        .join(Profile, Profile.user_id == Match.user_id)
        .join(AISettings, AISettings.user_id == Match.user_id)
        .join(
            Subscription,
            (Subscription.user_id == Match.user_id)
            & (Subscription.source_id == Job.source_id),
        )
        .where(
            AISettings.enabled.is_(True),
            AISettings.consent.is_(True),
            Match.disqualified.is_(False),
            Match.total >= MIN_SCORE,
            Job.status == "active",
            or_(Match.ai_hash.is_(None), Match.ai_hash != Job.content_hash),
            or_(Match.ai_attempted_at.is_(None), Match.ai_attempted_at <= cutoff),
        )
        .order_by(Match.total.desc(), Match.job_id)
        .limit(BATCH)
    )
    with Session(engine) as db:
        return [Candidate(*row) for row in db.execute(query).all()]


def claim(candidate: Candidate, now: datetime) -> tuple[str, str, str | None] | None:
    with Session(engine) as db:
        settings = db.get(AISettings, candidate.user_id)
        if not settings or not settings.enabled or not settings.consent:
            return None
        values = settings.provider, settings.model, settings.encrypted_key
        result = db.execute(
            update(Match)
            .where(Match.user_id == candidate.user_id, Match.job_id == candidate.job_id)
            .values(ai=None, ai_hash=None, ai_attempted_at=now)
        )
        db.commit()
        if result.rowcount != 1:
            return None
        return values


def store(candidate: Candidate, payload: dict, now: datetime) -> None:
    with Session(engine) as db:
        current = db.scalar(select(Job.content_hash).where(Job.id == candidate.job_id))
        if current != candidate.content_hash:
            return
        db.execute(
            update(Match)
            .where(
                Match.user_id == candidate.user_id,
                Match.job_id == candidate.job_id,
                Match.ai_attempted_at == now,
            )
            .values(ai=payload, ai_hash=candidate.content_hash)
        )
        db.commit()


def process(candidate: Candidate, now: datetime) -> None:
    settings = claim(candidate, now)
    if not settings:
        return
    provider_name, model, encrypted_key = settings
    try:
        key = decrypt_key(encrypted_key) if encrypted_key else None
        provider = provider_for(provider_name, model, key)
        profile = CareerProfile.model_validate(candidate.preferences)
        insight = analyze(
            provider,
            profile,
            candidate.title,
            candidate.location,
            candidate.description,
        )
    except (AIError, RuntimeError, ValueError, OSError) as exc:
        log.warning(
            "AI insight skipped for user %d job %d (%s)",
            candidate.user_id,
            candidate.job_id,
            type(exc).__name__,
        )
        return
    store(candidate, insight.model_dump(), now)


def enrich() -> None:
    now = datetime.now(UTC)
    used: Counter[int] = Counter()
    for candidate in candidates(now):
        if used[candidate.user_id] >= PER_USER:
            continue
        used[candidate.user_id] += 1
        process(candidate, now)
