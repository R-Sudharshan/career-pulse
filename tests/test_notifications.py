from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.main import app
from backend.models import Job, Match, Source, Subscription
from backend.notify import email, telegram
from backend.notify.dispatch import RETRY_DELAY, claim, deliver

MORNING = datetime(2026, 3, 1, 8, 59, tzinfo=UTC)
ALICE = {"Authorization": "Bearer alice"}
BOB = {"Authorization": "Bearer bob"}
PREFS = {"destination": "reader@example.org", "alerts": True, "digest": True}


def seed(db: Session) -> None:
    source = Source(url="https://jobs.lever.co/acme", ats="lever", identifier="acme")
    db.add(source)
    db.flush()
    db.add(Subscription(user_id=1, source_id=source.id))
    for title, total in [
        ("Alert", 85),
        ("Digest A", 71),
        ("Digest B", 70),
        ("Unknown", None),
        ("Low", 69),
        ("Excluded", 99),
        ("Stale", 99),
    ]:
        job = Job(
            source_id=source.id,
            posting_id=title,
            title=title,
            location="",
            apply_url="https://jobs.lever.co/acme/job",
            description="",
            content_hash="hash",
            last_seen_at=MORNING,
            status="stale" if title == "Stale" else "active",
        )
        db.add(job)
        db.flush()
        db.add(
            Match(
                user_id=1,
                job_id=job.id,
                total=total,
                disqualified=title == "Excluded",
                dimensions={},
                salary_state="unavailable",
                explanation={"recommendation": "Worth reviewing."},
            )
        )
    db.commit()


def test_alert_then_digest_after_restart(engine, monkeypatch):
    alice = TestClient(app, headers=ALICE)
    bob = TestClient(app, headers=BOB)
    assert TestClient(app).get("/notifications").status_code == 401
    assert not alice.get("/notifications/settings").json()["alerts"]
    assert (
        alice.put(
            "/notifications/settings", json={**PREFS, "destination": "a@b.com, c@b.com"}
        ).status_code
        == 422
    )
    alice.put("/notifications/settings", json=PREFS).raise_for_status()
    send = Mock(return_value="sent")
    monkeypatch.setattr(email, "send", send)
    with Session(engine) as db:
        seed(db)
        deliver(db, 1, MORNING, "alert")
        deliver(db, 1, MORNING, "digest")
    assert send.call_count == 1 and "Alert · acme · 85/100" in send.call_args.args[2]
    noon = MORNING.replace(hour=12)
    with Session(engine) as db:
        deliver(db, 1, noon, "alert")
        deliver(db, 1, noon, "digest")
        deliver(db, 1, noon, "digest")
    assert send.call_count == 2
    assert all(name in send.call_args.args[2] for name in ("Digest A", "Digest B"))
    assert {r["title"] for r in alice.get("/notifications").json()} == {
        "Alert",
        "Digest A",
        "Digest B",
    }
    assert bob.get("/notifications").json() == []
    assert bob.get("/notifications/settings").json()["destination"] == ""


def test_retry_rechecks_subscription_and_uncertain_claim_survives(engine, monkeypatch):
    alice = TestClient(app, headers=ALICE)
    alice.put("/notifications/settings", json=PREFS).raise_for_status()
    send = Mock(return_value="retry")
    monkeypatch.setattr(email, "send", send)
    with Session(engine) as db:
        seed(db)
        deliver(db, 1, MORNING, "alert")
        deliver(db, 1, MORNING + timedelta(minutes=1), "alert")
    assert (
        send.call_count == 1
        and alice.get("/notifications").json()[0]["status"] == "retry"
    )
    alice.delete("/sources/1")
    later = MORNING + RETRY_DELAY
    with Session(engine) as db:
        deliver(db, 1, later, "alert")
        assert send.call_count == 1
        db.add(Subscription(user_id=1, source_id=1))
        db.commit()
        assert (
            claim(db, 1, later, "alert") is not None
        )  # Process exits before recording a response.
    alice.put(
        "/notifications/settings",
        json={**PREFS, "destination": "42", "channel": "telegram"},
    ).raise_for_status()
    monkeypatch.setattr(telegram, "send", send)
    with Session(engine) as db:
        deliver(db, 1, later + timedelta(days=1), "alert")
    assert (
        send.call_count == 1
        and alice.get("/notifications").json()[0]["status"] == "uncertain"
    )
