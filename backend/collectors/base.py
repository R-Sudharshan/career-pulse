from dataclasses import dataclass
from typing import Protocol

from backend.models import Source
from backend.security import web_url


@dataclass(frozen=True)
class Posting:
    posting_id: str
    title: str
    location: str
    apply_url: str
    description: str

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("Missing job title")
        web_url(self.apply_url)


class Collector(Protocol):
    def validate(self, url: str) -> bool: ...
    def fetch_jobs(self, source: Source) -> list[Posting]: ...
