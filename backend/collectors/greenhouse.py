from pydantic import BaseModel

from backend.collectors.base import Posting
from backend.collectors.http import fetch_json
from backend.matching.salary import disclosed_annual_range
from backend.matching.skills import plain
from backend.models import Source
from backend.security import web_url

HOSTS = {"boards.greenhouse.io", "job-boards.greenhouse.io"}


class Location(BaseModel):
    name: str


class Entry(BaseModel):
    id: int | str = ""
    title: str
    absolute_url: str
    location: Location
    content: str = ""


class Metadata(BaseModel):
    total: int


class Board(BaseModel):
    jobs: list[Entry]
    meta: Metadata | None = None


def validate(url: str) -> bool:
    return web_url(url).hostname in HOSTS


def normalize(data: object) -> list[Posting]:
    board = Board.model_validate(data)
    if board.meta and board.meta.total != len(board.jobs):
        raise ValueError("Incomplete Greenhouse snapshot")
    return [
        Posting(
            str(j.id),
            j.title,
            j.location.name,
            j.absolute_url,
            j.content,
            disclosed_annual_range(plain(j.content)),
        )
        for j in board.jobs
    ]


def fetch_jobs(source: Source) -> list[Posting]:
    endpoint = f"https://boards-api.greenhouse.io/v1/boards/{source.identifier}/jobs?content=true"
    return normalize(fetch_json(endpoint))
