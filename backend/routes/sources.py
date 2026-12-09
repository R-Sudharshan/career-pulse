import socket

from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert

from backend.collectors.detect import detect
from backend.matching.store import score_subscription
from backend.models import Profile, Source, Subscription, User
from backend.routes.auth import Account, Database
from backend.schemas import BoardView, SourceInput
from backend.security import public_address

router = APIRouter(prefix="/sources")


@router.get("", response_model=list[BoardView])
def sources(db: Database, user: Account):
    return db.scalars(
        select(Source)
        .join(Subscription)
        .where(Subscription.user_id == user.id)
        .order_by(Source.id)
    ).all()


@router.post("", response_model=BoardView)
def subscribe(body: SourceInput, db: Database, user: Account):
    try:
        ats, identifier, canonical = detect(body.url)
        public_address(body.url)
    except (ValueError, socket.gaierror) as exc:
        raise HTTPException(
            422, "Expected a public Greenhouse or Lever board URL"
        ) from exc
    db.get(User, user.id, with_for_update=True)
    db.execute(
        insert(Source)
        .values(ats=ats, identifier=identifier, url=canonical)
        .on_conflict_do_nothing()
    )
    board = db.scalars(
        select(Source)
        .where(Source.ats == ats, Source.identifier == identifier)
        .with_for_update()
    ).one()
    added = db.scalar(
        insert(Subscription)
        .values(user_id=user.id, source_id=board.id)
        .on_conflict_do_nothing()
        .returning(Subscription.source_id)
    )
    if added and (profile := db.get(Profile, user.id)):
        score_subscription(db, profile, [board.id])
    db.commit()
    return board


@router.delete("/{source_id}", status_code=204)
def unsubscribe(source_id: int, db: Database, user: Account) -> Response:
    db.execute(
        delete(Subscription).where(
            Subscription.source_id == source_id, Subscription.user_id == user.id
        )
    )
    db.commit()
    return Response(status_code=204)
