import hashlib
import ipaddress
import socket
from urllib.parse import SplitResult, urlsplit


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def web_url(url: str) -> SplitResult:
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise ValueError("Expected a web URL")
    if parts.username is not None or parts.password is not None or "\\" in url:
        raise ValueError("Invalid web URL")
    if parts.port not in {None, 80, 443} or any(c.isspace() for c in url):
        raise ValueError("Invalid web address")
    return parts


def public_address(url: str) -> str:
    parts = web_url(url)
    host = parts.hostname.rstrip(".")
    if host == "localhost" or host.endswith(".localhost"):
        raise ValueError("Expected a public host")
    records = socket.getaddrinfo(host, parts.port, type=socket.SOCK_STREAM)
    for record in records:
        address = ipaddress.ip_address(record[4][0])
        if not address.is_global or address.is_multicast or address.is_reserved:
            raise ValueError("Expected public addresses only")
    if not records:
        raise ValueError("Host has no addresses")
    return records[0][4][0]
