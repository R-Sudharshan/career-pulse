import re

from backend.collectors import greenhouse, lever
from backend.collectors.base import Collector
from backend.security import web_url


def detect(url: str) -> tuple[str, str, str]:
    parts = web_url(url)
    identifier = parts.path.strip("/").split("/")[0]
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", identifier):
        raise ValueError("Missing or invalid board name")
    for ats, collector in (("greenhouse", greenhouse), ("lever", lever)):
        if collector.validate(url):
            return ats, identifier, f"https://{parts.hostname}/{identifier}"
    raise ValueError("Use a Greenhouse or Lever board URL")


def collector_for(ats: str) -> Collector:
    return {"greenhouse": greenhouse, "lever": lever}[ats]
