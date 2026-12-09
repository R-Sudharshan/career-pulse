import json
from urllib.parse import urljoin, urlunsplit

from urllib3 import HTTPConnectionPool, HTTPSConnectionPool, Timeout

from backend.security import public_address, web_url

MAX_BYTES = 16 * 1024 * 1024
MAX_REDIRECTS = 3
TIMEOUT = Timeout(connect=5, read=15)
REDIRECTS = {301, 302, 303, 307, 308}


def pinned_pool(url: str) -> HTTPConnectionPool:
    parts = web_url(url)
    ip = public_address(url)
    if parts.scheme == "http":
        return HTTPConnectionPool(ip, parts.port, timeout=TIMEOUT)
    # Pin the socket address but keep the original name for TLS verification.
    return HTTPSConnectionPool(
        ip,
        parts.port,
        timeout=TIMEOUT,
        server_hostname=parts.hostname,
        assert_hostname=parts.hostname,
    )


def fetch_json(url: str) -> object:
    for _ in range(MAX_REDIRECTS + 1):
        parts = web_url(url)
        path = urlunsplit(("", "", parts.path or "/", parts.query, ""))
        headers = {
            "Host": parts.netloc,
            "User-Agent": "CareerPulse/0.1 (job board monitor)",
            "Accept-Encoding": "identity",
        }
        with (
            pinned_pool(url) as pool,
            pool.urlopen(
                "GET",
                path,
                headers=headers,
                redirect=False,
                retries=False,
                preload_content=False,
            ) as response,
        ):
            if response.status in REDIRECTS and response.headers.get("Location"):
                url = urljoin(url, response.headers["Location"])
                continue
            if response.status != 200:
                raise ValueError(f"Board returned HTTP {response.status}")
            data = response.read(MAX_BYTES + 1, decode_content=False)
            if len(data) > MAX_BYTES:
                raise ValueError("Board exceeds snapshot limit")
            return json.loads(data)
    raise ValueError("Too many board redirects")
