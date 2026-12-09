from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, update
from sqlalchemy.orm import Session

from backend import models, scheduler
from backend.collectors import greenhouse
from backend.main import app
from backend.models import Base, Source, User
from backend.security import token_hash

URL = "https://boards.greenhouse.io/example/jobs/7"
ENTRY = {
    "id": 7,
    "title": "Engineer",
    "location": {"name": "Boston"},
    "absolute_url": URL,
}
ALICE = {"Authorization": "Bearer alice"}
BOB = {"Authorization": "Bearer bob"}


@pytest.fixture
def engine(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path}/test.sqlite")
    Base.metadata.create_all(engine)
    monkeypatch.setattr(models, "engine", engine)
    monkeypatch.setattr(scheduler, "engine", engine)
    monkeypatch.setattr(
        "socket.getaddrinfo",
        lambda *a, **kw: [(None, None, None, None, ("8.8.8.8", 443))],
    )
    with Session(engine) as db:
        db.add_all([User(token_hash=token_hash(name)) for name in ("alice", "bob")])
        db.commit()
    yield engine
    engine.dispose()


def due_again(engine):
    with engine.begin() as db:
        db.execute(update(Source).values(last_fetched=None))


def test_shared_fetch_and_independent_subscriptions(engine, monkeypatch):
    client = TestClient(app)
    assert client.get("/jobs").status_code == 401
    first = client.post("/sources", json={"url": URL}, headers=ALICE).json()
    second = client.post("/sources", json={"url": URL}, headers=BOB).json()
    assert first["id"] == second["id"]
    fetch = Mock(return_value={"jobs": [ENTRY]})
    monkeypatch.setattr(greenhouse, "fetch_json", fetch)
    scheduler.poll()
    scheduler.poll()
    fetch.assert_called_once()
    listing = client.get("/jobs", headers=ALICE).json()
    assert listing[0]["title"] == "Engineer"
    assert client.get("/jobs", headers=BOB).json() == listing
    due_again(engine)
    fetch.return_value = {"jobs": [{}]}
    scheduler.poll()
    assert client.get("/jobs", headers=ALICE).json() == listing
    client.delete(f"/sources/{first['id']}", headers=ALICE)
    assert client.get("/jobs", headers=ALICE).json() == []
    assert client.get("/jobs", headers=BOB).json() == listing


def test_stale_job_reopens_with_same_identity(engine, monkeypatch):
    client = TestClient(app, headers=ALICE)
    client.post("/sources", json={"url": URL})
    batches = [[ENTRY], [], [dict(ENTRY, title="Senior engineer")]]
    monkeypatch.setattr(
        greenhouse, "fetch_json", Mock(side_effect=[{"jobs": b} for b in batches])
    )
    scheduler.poll()
    original = client.get("/jobs").json()[0]
    due_again(engine)
    scheduler.poll()
    assert client.get("/jobs").json() == []
    due_again(engine)
    scheduler.poll()
    assert client.get("/jobs").json() == [dict(original, title="Senior engineer")]
