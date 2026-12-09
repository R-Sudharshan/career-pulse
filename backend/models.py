from datetime import date, datetime

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Text,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from backend.config import DATABASE_URL

engine = create_engine(DATABASE_URL)


def database():
    with Session(engine) as session:
        yield session


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(unique=True)


class Source(Base):
    __tablename__ = "sources"
    __table_args__ = (UniqueConstraint("ats", "identifier"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    url: Mapped[str]
    ats: Mapped[str]
    identifier: Mapped[str]
    last_fetched: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Subscription(Base):
    __tablename__ = "user_sources"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"), primary_key=True)


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (UniqueConstraint("source_id", "posting_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"))
    posting_id: Mapped[str]
    title: Mapped[str]
    location: Mapped[str]
    apply_url: Mapped[str]
    description: Mapped[str]
    content_hash: Mapped[str]
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str]
    pay: Mapped[dict | None] = mapped_column(JSON)


class Profile(Base):
    __tablename__ = "profiles"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    preferences: Mapped[dict] = mapped_column(JSON)


class Match(Base):
    __tablename__ = "matches"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), primary_key=True)
    dimensions: Mapped[dict] = mapped_column(JSON)
    total: Mapped[float | None]
    explanation: Mapped[dict] = mapped_column(JSON)
    salary_state: Mapped[str]
    disqualified: Mapped[bool]
    ai: Mapped[dict | None] = mapped_column(JSON)
    ai_hash: Mapped[str | None]
    ai_attempted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AISettings(Base):
    __tablename__ = "ai_settings"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    provider: Mapped[str]
    model: Mapped[str]
    enabled: Mapped[bool]
    consent: Mapped[bool]
    encrypted_key: Mapped[str | None] = mapped_column(Text)


class Resume(Base):
    __tablename__ = "resumes"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    filename: Mapped[str]
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class NotificationSettings(Base):
    __tablename__ = "notification_settings"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    preferences: Mapped[dict] = mapped_column(JSON)
    last_digest: Mapped[date | None]
    retry_after: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Notification(Base):
    __tablename__ = "notifications"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), primary_key=True)
    kind: Mapped[str]
    channel: Mapped[str]
    status: Mapped[str]
    attempted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
