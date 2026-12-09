import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from urllib3.exceptions import HTTPError

from backend.collectors.detect import collector_for
from backend.config import POLL_MINUTES
from backend.matching.store import score_changes
from backend.models import Source, Subscription, engine
from backend.security import public_address
from backend.snapshot import reconcile

log = logging.getLogger(__name__)


def refresh(db: Session, board: Source, now: datetime) -> None:
    board.last_fetched = now
    db.commit()
    try:
        public_address(board.url)
        postings = collector_for(board.ats).fetch_jobs(board)
    except (HTTPError, OSError, ValueError) as exc:
        log.warning("Skipped source %d (%s)", board.id, type(exc).__name__)
        return
    db.get(Source, board.id, with_for_update=True)
    changed = reconcile(db, board, postings, now)
    score_changes(db, board.id, changed)
    db.commit()


def poll() -> None:
    now = datetime.now(UTC)
    cutoff = now - timedelta(minutes=POLL_MINUTES)
    due = (
        select(Source)
        .where(
            Source.id.in_(select(Subscription.source_id)),
            or_(Source.last_fetched.is_(None), Source.last_fetched <= cutoff),
        )
        .order_by(Source.id)
    )
    with Session(engine) as db:
        for board in db.scalars(due).all():
            refresh(db, board, datetime.now(UTC))
