import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend import models, scheduler
from backend.ai import enrich as ai_enrich
from backend.models import Base, User
from backend.security import token_hash


@pytest.fixture
def engine(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path}/test.sqlite")
    Base.metadata.create_all(engine)
    monkeypatch.setattr(models, "engine", engine)
    monkeypatch.setattr(scheduler, "engine", engine)
    monkeypatch.setattr(ai_enrich, "engine", engine)
    monkeypatch.setattr(
        "socket.getaddrinfo",
        lambda *a, **kw: [(None, None, None, None, ("8.8.8.8", 443))],
    )
    with Session(engine) as db:
        db.add_all([User(token_hash=token_hash(name)) for name in ("alice", "bob")])
        db.commit()
    yield engine
    engine.dispose()
