from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from backend.models import Job, Notification, NotificationSettings
from backend.notify.preferences import Preferences
from backend.routes.auth import Account, Database

router = APIRouter(prefix="/notifications")
HISTORY_LIMIT = 50


class Delivery(BaseModel):
    title: str
    kind: str
    channel: str
    status: str
    attempted_at: datetime


@router.get("/settings")
def settings(db: Database, user: Account) -> Preferences:
    row = db.get(NotificationSettings, user.id)
    return Preferences.model_validate(row.preferences) if row else Preferences()


@router.put("/settings")
def save(body: Preferences, db: Database, user: Account) -> Preferences:
    prefs = body.model_dump()
    db.execute(
        insert(NotificationSettings)
        .values(user_id=user.id, preferences=prefs)
        .on_conflict_do_update(
            index_elements=[NotificationSettings.user_id], set_={"preferences": prefs}
        )
    )
    db.commit()
    return body


@router.get("", response_model=list[Delivery])
def history(db: Database, user: Account):
    query = (
        select(
            Job.title,
            Notification.kind,
            Notification.channel,
            Notification.status,
            Notification.attempted_at,
        )
        .select_from(Notification)
        .join(Job)
        .where(Notification.user_id == user.id)
        .order_by(Notification.attempted_at.desc(), Notification.job_id.desc())
        .limit(HISTORY_LIMIT)
    )
    return db.execute(query).mappings().all()
