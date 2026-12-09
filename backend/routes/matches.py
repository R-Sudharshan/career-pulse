from fastapi import APIRouter
from sqlalchemy import select

from backend.ai.analysis import Insight
from backend.matching.score import Result
from backend.models import Job, Match, Source, Subscription
from backend.routes.auth import Account, Database
from backend.schemas import JobView

router = APIRouter()


class MatchView(JobView, Result):
    ai: Insight | None = None


@router.get("/matches", response_model=list[MatchView])
def matches(db: Database, user: Account):
    query = (
        select(
            Job.id,
            Job.title,
            Job.location,
            Job.apply_url,
            Source.identifier.label("company"),
            Match.total,
            Match.dimensions,
            Match.salary_state,
            Match.disqualified,
            Match.explanation,
            Match.ai,
        )
        .select_from(Match)
        .join(Job)
        .join(Source)
        .join(Subscription, Subscription.source_id == Source.id)
        .where(
            Match.user_id == user.id,
            Subscription.user_id == user.id,
            Job.status == "active",
        )
        .order_by(Match.disqualified, Match.total.desc().nulls_last(), Job.id)
    )
    return db.execute(query).mappings().all()
