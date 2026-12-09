import hashlib
import json
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.collectors.base import Posting
from backend.models import Job, Source


def digest(*fields: str) -> str:
    return hashlib.sha256(json.dumps(fields).encode()).hexdigest()


def reconcile(
    db: Session, source: Source, postings: list[Posting], now: datetime
) -> list[Job]:
    stored = db.scalars(select(Job).where(Job.source_id == source.id))
    previous = {job.posting_id: job for job in stored}
    seen = set()
    changed = []
    for item in postings:
        key = item.posting_id or digest(
            source.identifier, item.title, item.location, item.apply_url
        )
        if key in seen:
            continue
        seen.add(key)
        job = previous.pop(key, None) or Job(source_id=source.id, posting_id=key)
        fingerprint = digest(
            item.title,
            item.location,
            item.apply_url,
            item.description,
            item.pay.model_dump_json() if item.pay else "",
        )
        if job.content_hash != fingerprint or job.status != "active":
            changed.append(job)
        if job.content_hash != fingerprint:
            job.title, job.location = item.title, item.location
            job.apply_url, job.description = item.apply_url, item.description
            job.content_hash = fingerprint
            job.pay = item.pay.model_dump() if item.pay else None
        job.status, job.last_seen_at = "active", now
        db.add(job)
    for job in previous.values():
        job.status = "stale"
    db.flush()
    return changed
