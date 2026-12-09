from unittest.mock import Mock

from fastapi.testclient import TestClient
from sqlalchemy import update

from backend import scheduler
from backend.collectors import lever
from backend.main import app
from backend.matching import store
from backend.models import Source

URL = "https://jobs.lever.co/test-company"


def test_match_lifecycle(engine, monkeypatch):
    alice = TestClient(app, headers={"Authorization": "Bearer alice"})
    bob = TestClient(app, headers={"Authorization": "Bearer bob"})
    assert TestClient(app).get("/matches").status_code == 401
    board = alice.post("/sources", json={"url": URL}).json()
    alice.put("/profile", json={"roles": ["Engineer"]}).raise_for_status()
    posting = {
        "text": "Engineer",
        "id": "1",
        "hostedUrl": URL + "/1",
        "categories": {},
        "salaryRange": {
            "currency": "USD",
            "interval": "yearly",
            "min": 100,
            "max": 150,
        },
    }
    fetch = Mock(return_value=[posting])
    monkeypatch.setattr(lever, "fetch_json", fetch)
    scoring = Mock(wraps=store.score)
    monkeypatch.setattr(store, "score", scoring)
    scheduler.poll()
    assert alice.get("/matches").json()[0]["total"] == 100
    bob.put("/profile", json={"salary_min": 200}).raise_for_status()
    assert bob.get("/matches").json() == []
    bob.post("/sources", json={"url": URL}).raise_for_status()
    assert bob.get("/matches").json()[0]["disqualified"]
    bob.put("/profile", json={"salary_min": 120}).raise_for_status()
    assert bob.get("/matches").json()[0]["total"] == 50
    assert alice.get("/matches").json()[0]["total"] == 100
    scoring.reset_mock()

    def refresh():
        with engine.begin() as db:
            db.execute(update(Source).values(last_fetched=None))
        scheduler.poll()

    refresh()
    scoring.assert_not_called()
    posting["salaryRange"]["max"] = 115
    refresh()
    assert bob.get("/matches").json()[0]["disqualified"]
    fetch.return_value = []
    refresh()
    assert alice.get("/matches").json() == []
    fetch.return_value = [posting]
    refresh()
    assert len(alice.get("/matches").json()) == 1
    alice.delete(f"/sources/{board['id']}")
    assert alice.get("/matches").json() == [] and len(bob.get("/matches").json()) == 1
