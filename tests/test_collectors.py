from unittest.mock import Mock

import pytest

from backend.collectors import greenhouse, lever
from backend.collectors.detect import detect
from backend.models import Source


def test_partial_greenhouse_snapshot_is_rejected():
    with pytest.raises(ValueError, match="Incomplete"):
        greenhouse.normalize({"jobs": [], "meta": {"total": 3}})


def test_board_url_canonicalization():
    assert detect("https://jobs.lever.co/acme/123?tracking=1") == (
        "lever",
        "acme",
        "https://jobs.lever.co/acme",
    )
    with pytest.raises(ValueError):
        detect("https://jobs.lever.co.example.org/acme")


def test_full_lever_page_is_not_a_complete_snapshot(monkeypatch):
    row = {"text": "QA", "hostedUrl": "https://jobs.lever.co/acme/3", "categories": {}}
    fetch = Mock(side_effect=[[row], []])
    monkeypatch.setattr(lever, "PAGE_SIZE", 1)
    monkeypatch.setattr(lever, "fetch_json", fetch)
    assert lever.fetch_jobs(Source(identifier="acme"))[0].title == "QA"
    assert fetch.call_args.args[0].endswith("limit=1&skip=1")
