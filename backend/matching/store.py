from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from backend.matching.profile import CareerProfile
from backend.matching.salary import PayRange
from backend.matching.score import score
from backend.models import Job, Match, Profile, Subscription


def save_scores(db: Session, profile: Profile, jobs: list[Job]) -> None:
    preferences = CareerProfile.model_validate(profile.preferences)
    for job in jobs:
        pay = PayRange.model_validate(job.pay) if job.pay else None
        result = score(
            preferences, job.title, job.location, job.description, pay
        ).model_dump()
        result.update(ai=None, ai_hash=None, ai_attempted_at=None)
        statement = insert(Match).values(
            user_id=profile.user_id, job_id=job.id, **result
        )
        db.execute(
            statement.on_conflict_do_update(
                index_elements=[Match.user_id, Match.job_id], set_=result
            )
        )


def score_changes(db: Session, source_id: int, jobs: list[Job]) -> None:
    if not jobs:
        return
    subscribers = select(Subscription.user_id).where(
        Subscription.source_id == source_id
    )
    profiles = db.scalars(select(Profile).where(Profile.user_id.in_(subscribers)))
    for profile in profiles:
        save_scores(db, profile, jobs)


def score_subscription(db: Session, profile: Profile, source_ids: list[int]) -> None:
    jobs = select(Job).where(Job.source_id.in_(source_ids), Job.status == "active")
    save_scores(db, profile, list(db.scalars(jobs)))
