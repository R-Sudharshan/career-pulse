from datetime import UTC, datetime, timedelta

from sqlalchemy import or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from backend.models import (
    Job,
    Match,
    Notification,
    NotificationSettings,
    Source,
    Subscription,
    engine,
)
from backend.notify import email, telegram
from backend.notify.messages import Entry, batch
from backend.notify.preferences import Preferences

DIGEST_HOUR_UTC = 9
RETRY_DELAY = timedelta(minutes=30)
BATCH_LIMIT = 50
SUBJECTS = {"alert": "CareerPulse match alert", "digest": "CareerPulse daily digest"}


def candidates(db: Session, user_id: int, prefs: Preferences, kind: str) -> list[Entry]:
    claimed = select(Notification.job_id).where(
        Notification.user_id == user_id, Notification.status != "retry"
    )
    floor = prefs.alert_threshold if kind == "alert" else prefs.digest_threshold
    query = (
        select(
            Job.id,
            Job.title,
            Source.identifier,
            Match.total,
            Match.explanation,
            Job.apply_url,
        )
        .select_from(Match)
        .join(Job)
        .join(Source)
        .join(Subscription, Subscription.source_id == Source.id)
        .where(
            Match.user_id == user_id,
            Subscription.user_id == user_id,
            Job.status == "active",
            Match.disqualified.is_(False),
            Match.total >= floor,
            Job.id.not_in(claimed),
        )
    )
    if kind == "digest" and prefs.alerts:
        query = query.where(Match.total < prefs.alert_threshold)
    rows = db.execute(query.order_by(Match.total.desc(), Job.id).limit(BATCH_LIMIT))
    return [
        Entry(job, title, company, score, evidence["recommendation"], url)
        for job, title, company, score, evidence, url in rows
    ]


def claim(db: Session, uid: int, now: datetime, kind: str):
    row = db.get(NotificationSettings, uid, with_for_update=True)
    prefs = Preferences.model_validate(row.preferences)
    if row.retry_after and row.retry_after.replace(tzinfo=UTC) > now:
        return None
    if kind == "alert" and not prefs.alerts:
        return None
    if kind == "digest" and (
        not prefs.digest or now.hour < DIGEST_HOUR_UTC or row.last_digest == now.date()
    ):
        return None
    ids, text = batch(candidates(db, uid, prefs, kind), prefs.channel == "telegram")
    if not ids:
        return None
    # Commit an uncertain outcome before I/O. A crash must never cause a replay.
    values = {
        "kind": kind,
        "channel": prefs.channel,
        "status": "uncertain",
        "attempted_at": now,
    }
    statement = insert(Notification).values(
        [{"user_id": uid, "job_id": job, **values} for job in ids]
    )
    db.execute(
        statement.on_conflict_do_update(
            index_elements=[Notification.user_id, Notification.job_id],
            set_=values,
            where=Notification.status == "retry",
        )
    )
    if kind == "digest":
        row.last_digest = now.date()
    db.commit()
    return prefs, ids, text


def deliver(db: Session, uid: int, now: datetime, kind: str) -> None:
    delivery = claim(db, uid, now, kind)
    if not delivery:
        db.rollback()
        return
    prefs, ids, text = delivery
    send = email.send if prefs.channel == "email" else telegram.send
    status = send(prefs.destination, SUBJECTS[kind], text)
    db.execute(
        update(Notification)
        .where(Notification.user_id == uid, Notification.job_id.in_(ids))
        .values(status=status)
    )
    if status == "retry":
        row = db.get(NotificationSettings, uid, with_for_update=True)
        row.retry_after = now + RETRY_DELAY
        if kind == "digest":
            row.last_digest = None
    db.commit()


def dispatch() -> None:
    now = datetime.now(UTC)
    with Session(engine) as db:
        due = select(NotificationSettings.user_id).where(
            or_(
                NotificationSettings.retry_after.is_(None),
                NotificationSettings.retry_after <= now,
            )
        )
        for uid in db.scalars(due).all():
            deliver(db, uid, now, "alert")
            deliver(db, uid, now, "digest")
