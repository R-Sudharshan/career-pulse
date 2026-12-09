from fastapi import APIRouter
from sqlalchemy import select

from backend.matching.profile import CareerProfile
from backend.matching.store import score_subscription
from backend.models import Profile, Source, Subscription, User
from backend.routes.auth import Account, Database

router = APIRouter(prefix="/profile")


@router.get("")
def read_profile(db: Database, user: Account) -> CareerProfile:
    profile = db.get(Profile, user.id)
    return (
        CareerProfile.model_validate(profile.preferences)
        if profile
        else CareerProfile()
    )


@router.put("")
def save_profile(body: CareerProfile, db: Database, user: Account) -> CareerProfile:
    db.get(User, user.id, with_for_update=True)
    boards = (
        select(Source.id)
        .join(Subscription)
        .where(Subscription.user_id == user.id)
        .order_by(Source.id)
        .with_for_update(of=Source)
    )
    source_ids = list(db.scalars(boards))
    profile = db.merge(Profile(user_id=user.id, preferences=body.model_dump()))
    score_subscription(db, profile, source_ids)
    db.commit()
    return body
