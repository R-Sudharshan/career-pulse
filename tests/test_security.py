from unittest.mock import MagicMock

import pytest

from backend.collectors import http
from backend.security import public_address


@pytest.mark.parametrize(
    "address", ["127.0.0.1", "169.254.169.254", "10.0.0.1", "::1", "fe80::1"]
)
def test_one_nonpublic_answer_blocks_entire_host(monkeypatch, address):
    answers = [(0, 0, 0, "", (ip, 443)) for ip in ("8.8.8.8", address)]
    monkeypatch.setattr("socket.getaddrinfo", lambda *args, **kwargs: answers)
    with pytest.raises(ValueError):
        public_address("https://example.org")


def test_redirect_resolves_again_before_connecting(monkeypatch):
    answers = iter(["8.8.8.8", "127.0.0.1"])
    monkeypatch.setattr(
        "socket.getaddrinfo", lambda *a, **kw: [(0, 0, 0, "", (next(answers), 443))]
    )
    pool = MagicMock()
    pool.return_value.__enter__.return_value = pool.return_value
    response = pool.return_value.urlopen.return_value.__enter__.return_value
    response.status, response.headers = 302, {"Location": "/next"}
    monkeypatch.setattr(http, "HTTPSConnectionPool", pool)
    with pytest.raises(ValueError, match="public"):
        http.fetch_json("https://example.org/first")
    assert pool.call_count == 1
    assert pool.call_args.args[0] == "8.8.8.8"
    assert pool.call_args.kwargs["server_hostname"] == "example.org"
