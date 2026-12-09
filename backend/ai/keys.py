import os

from cryptography.fernet import Fernet, InvalidToken


def cipher() -> Fernet:
    value = os.getenv("FERNET_KEY", "")
    if not value:
        raise RuntimeError("FERNET_KEY is not configured")
    try:
        return Fernet(value.encode())
    except (TypeError, ValueError) as exc:
        raise RuntimeError("FERNET_KEY is invalid") from exc


def encrypt_key(value: str) -> str:
    return cipher().encrypt(value.encode()).decode()


def decrypt_key(value: str) -> str:
    try:
        return cipher().decrypt(value.encode()).decode()
    except InvalidToken as exc:
        raise ValueError("Stored AI key cannot be decrypted") from exc
