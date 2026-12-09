from pydantic import BaseModel, TypeAdapter

from backend.collectors.base import Posting
from backend.collectors.http import fetch_json
from backend.matching.salary import PayRange
from backend.models import Source
from backend.security import web_url

PAGE_SIZE = 100
MAX_PAGES = 100


class Categories(BaseModel):
    location: str = ""


class Entry(BaseModel):
    id: str = ""
    text: str
    hostedUrl: str
    categories: Categories
    descriptionPlain: str = ""
    salaryRange: dict | None = None


def disclosed_pay(data: dict | None) -> PayRange | None:
    if not data or any(
        data.get(key) is None for key in ("min", "max", "currency", "interval")
    ):
        return None
    return PayRange(
        low=data["min"],
        high=data["max"],
        currency=data["currency"],
        period=data["interval"],
    )


def validate(url: str) -> bool:
    return web_url(url).hostname == "jobs.lever.co"


def normalize(data: object) -> list[Posting]:
    entries = TypeAdapter(list[Entry]).validate_python(data)
    return [
        Posting(
            j.id,
            j.text,
            j.categories.location,
            j.hostedUrl,
            j.descriptionPlain,
            disclosed_pay(j.salaryRange),
        )
        for j in entries
    ]


def fetch_jobs(source: Source) -> list[Posting]:
    endpoint = f"https://api.lever.co/v0/postings/{source.identifier}?mode=json"
    jobs = []
    for page in range(MAX_PAGES):
        batch = normalize(
            fetch_json(f"{endpoint}&limit={PAGE_SIZE}&skip={page * PAGE_SIZE}")
        )
        jobs.extend(batch)
        if len(batch) < PAGE_SIZE:
            return jobs
    raise ValueError("Incomplete Lever snapshot")
