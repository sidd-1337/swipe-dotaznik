from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

import bcrypt
from jose import JWTError, jwt

from app.config import settings

# Kořen backendu (…/backend) pro vyhodnocení relativních cest ke klíčům.
_BACKEND_DIR = Path(__file__).resolve().parents[2]


def _resolve_key_path(path: str) -> Path:
    p = Path(path)
    return p if p.is_absolute() else _BACKEND_DIR / p


@lru_cache(maxsize=1)
def _private_key() -> str:
    """PEM privátního klíče pro podpis JWT (inline z env má přednost před souborem)."""
    if settings.JWT_PRIVATE_KEY:
        return settings.JWT_PRIVATE_KEY
    return _resolve_key_path(settings.JWT_PRIVATE_KEY_PATH).read_text(encoding="utf-8")


@lru_cache(maxsize=1)
def _public_key() -> str:
    """PEM veřejného klíče pro ověření JWT (inline z env má přednost před souborem)."""
    if settings.JWT_PUBLIC_KEY:
        return settings.JWT_PUBLIC_KEY
    return _resolve_key_path(settings.JWT_PUBLIC_KEY_PATH).read_text(encoding="utf-8")


def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except Exception:
        return False


def create_access_token(subject: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode = {"sub": subject, "exp": expire, "type": "access"}
    return jwt.encode(to_encode, _private_key(), algorithm=settings.ALGORITHM)


def create_refresh_token(subject: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode = {"sub": subject, "exp": expire, "type": "refresh"}
    return jwt.encode(to_encode, _private_key(), algorithm=settings.ALGORITHM)


def decode_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, _public_key(), algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None
