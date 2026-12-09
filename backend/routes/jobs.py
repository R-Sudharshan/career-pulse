from fastapi import APIRouter
from sqlalchemy import select

from backend.models import Job, Source, Subscription
from backend.routes.auth import Account, Database
from backend.schemas import JobView

router = APIRouter()


@router.get("/jobs", response_model=list[JobView])
def jobs(db: Database, user: Account):
    query = (
        select(
            Job.id,
            Job.title,
            Job.location,
            Job.apply_url,
            Source.identifier.label("company"),
        )
        .join(Source, Source.id == Job.source_id)
        .join(Subscription)
        .where(Subscription.user_id == user.id, Job.status == "active")
        .order_by(Job.id.desc())
    )
    return db.execute(query).mappings().all()
