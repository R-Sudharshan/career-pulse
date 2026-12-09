from datetime import UTC, datetime
from unittest.mock import Mock

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.ai import enrich
from backend.ai.analysis import Insight
from backend.ai.base import AIError
from backend.main import app
from backend.matching.profile import CareerProfile
from backend.matching.store import save_scores
from backend.models import AISettings, Job, Match, Profile, Source, Subscription

EXPLANATION = {
    "matched_skills": [],
    "missing_skills": [],
    "matched_roles": ["Engineer"],
    "location": "",
    "salary": "",
    "pay": None,
    "required_years": None,
    "missing_certifications": [],
    "exclusions": [],
    "recommendation": "Worth a closer look based on the available evidence.",
}


def seed(
    engine,
    jobs=(("Engineer", 80, False),),
    enabled=True,
    consent=True,
) -> None:
    with Session(engine) as db:
        source = Source(
            url="https://jobs.lever.co/acme", ats="lever", identifier="acme"
        )
        db.add(source)
        db.flush()
        db.add(Subscription(user_id=1, source_id=source.id))
        db.add(
            Profile(
                user_id=1,
                preferences=CareerProfile(roles=["Engineer"]).model_dump(),
            )
        )
        for title, total, disqualified in jobs:
            job = Job(
                source_id=source.id,
                posting_id=title,
                title=title,
                location="Remote",
                apply_url=f"https://jobs.lever.co/acme/{title}",
                description="Build things",
                content_hash=title,
                last_seen_at=datetime.now(UTC),
                status="active",
            )
            db.add(job)
            db.flush()
            db.add(
                Match(
                    user_id=1,
                    job_id=job.id,
                    total=total,
                    dimensions={},
                    explanation=EXPLANATION,
                    salary_state="unavailable",
                    disqualified=disqualified,
                )
            )
        db.add(
            AISettings(
                user_id=1,
                provider="ollama",
                model="test",
                enabled=enabled,
                consent=consent,
            )
        )
        db.commit()


def test_enrichment_is_advisory_cached_and_limited(engine, monkeypatch):
    seed(
        engine,
        jobs=(("High A", 90, False), ("High B", 80, False), ("High C", 75, False)),
    )
    analysis = Mock(
        return_value=Insight(
            summary="Close fit",
            strengths=["Role"],
            gaps=["Cloud"],
            suggestions=["Learn cloud"],
        )
    )
    monkeypatch.setattr(enrich, "analyze", analysis)
    enrich.enrich()
    assert analysis.call_count == 2
    with Session(engine) as db:
        matches = db.scalars(select(Match).where(Match.ai.is_not(None))).all()
        assert len(matches) == 2
        assert {match.total for match in matches} == {90, 80}
        assert all(match.ai["summary"] == "Close fit" for match in matches)
    rows = (
        TestClient(app, headers={"Authorization": "Bearer alice"})
        .get("/matches")
        .json()
    )
    assert rows[0]["ai"]["gaps"] == ["Cloud"]
    enrich.enrich()
    assert analysis.call_count == 3


def test_enrichment_requires_enablement_consent_and_relevance(engine, monkeypatch):
    seed(
        engine,
        jobs=(("Low", 69, False), ("Excluded", 99, True), ("High", 80, False)),
        enabled=False,
    )
    analysis = Mock(return_value=Insight(summary="Close fit"))
    monkeypatch.setattr(enrich, "analyze", analysis)
    enrich.enrich()
    analysis.assert_not_called()
    with Session(engine) as db:
        db.get(AISettings, 1).enabled = True
        db.commit()
    enrich.enrich()
    assert analysis.call_count == 1
    with Session(engine) as db:
        matches = db.scalars(select(Match).where(Match.ai.is_not(None))).all()
        assert len(matches) == 1 and matches[0].total == 80


def test_failed_enrichment_keeps_rule_score_and_backs_off(engine, monkeypatch):
    seed(engine)
    analysis = Mock(side_effect=AIError("provider failed"))
    monkeypatch.setattr(enrich, "analyze", analysis)
    enrich.enrich()
    assert analysis.call_count == 1
    with Session(engine) as db:
        match = db.get(Match, (1, 1))
        assert match.total == 80 and match.ai is None
        assert match.ai_attempted_at is not None
    enrich.enrich()
    assert analysis.call_count == 1


def test_rescoring_invalidates_ai(engine, monkeypatch):
    seed(engine)
    monkeypatch.setattr(
        enrich,
        "analyze",
        Mock(return_value=Insight(summary="Close fit")),
    )
    enrich.enrich()
    with Session(engine) as db:
        profile = db.get(Profile, 1)
        job = db.get(Job, 1)
        assert db.get(Match, (1, 1)).ai is not None
        save_scores(db, profile, [job])
        db.commit()
        match = db.get(Match, (1, 1))
        assert match.ai is None and match.ai_hash is None
        assert match.ai_attempted_at is None
