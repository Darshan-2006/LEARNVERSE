"""Security helpers: bcrypt hashing, JWT tokens, Fernet secret encryption, and sanitization."""

from __future__ import annotations

import base64
import hashlib
import re
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import bcrypt
import jwt
import nh3
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedError

_SECRET_PATTERN = re.compile(
    r"(sk-[A-Za-z0-9_-]{10,}|AIza[0-9A-Za-z_-]{20,}|rk-[A-Za-z0-9_-]{10,}|pk-[A-Za-z0-9_-]{10,})"
)


def hash_password(password: str) -> str:
    """Hash a plaintext password with bcrypt."""
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except ValueError:
        return False


def create_access_token(
    subject: str,
    extra_claims: dict[str, Any] | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    """Create a signed JWT access token."""
    settings = get_settings()
    now = datetime.now(UTC)
    expire = now + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    payload: dict[str, Any] = {
        "sub": subject,
        "type": "access",
        "iat": now,
        "exp": expire,
        "jti": str(uuid.uuid4()),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def create_refresh_token(subject: str, jti: str | None = None) -> tuple[str, str, datetime]:
    """Create a signed JWT refresh token and return (token, jti, expires_at)."""
    settings = get_settings()
    now = datetime.now(UTC)
    expire = now + timedelta(days=settings.refresh_token_expire_days)
    token_jti = jti or str(uuid.uuid4())
    payload: dict[str, Any] = {
        "sub": subject,
        "type": "refresh",
        "iat": now,
        "exp": expire,
        "jti": token_jti,
    }
    token = jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)
    return token, token_jti, expire


def decode_token(token: str, expected_type: str = "access") -> dict[str, Any]:
    """Decode and validate a JWT token."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
        )
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("Authentication token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedError("Invalid authentication token.") from exc

    if payload.get("type") != expected_type:
        raise UnauthorizedError(f"Expected {expected_type} token.")
    if not payload.get("sub"):
        raise UnauthorizedError("Token subject is missing.")
    return payload


def sanitize_user_text(value: str) -> str:
    """Strip potentially dangerous HTML/script payloads from user-supplied text."""
    return nh3.clean(value, tags=set()).replace("&amp;", "&").strip()


def _fernet_instance() -> Fernet:
    settings = get_settings()
    raw = (settings.credential_encryption_key or settings.secret_key).encode("utf-8")
    digest = hashlib.sha256(raw).digest()
    fernet_key = base64.urlsafe_b64encode(digest)
    return Fernet(fernet_key)


def encrypt_secret(plaintext: str) -> str:
    """Encrypt an API credential before persisting to the database."""
    return _fernet_instance().encrypt(plaintext.strip().encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str) -> str | None:
    """Decrypt a stored API credential. Returns None if ciphertext cannot be decrypted."""
    try:
        return _fernet_instance().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return None


def mask_secret(secret: str) -> str:
    """Return a non-reversible hint such as 'AIza...9xQp' for UI display."""
    cleaned = secret.strip()
    if len(cleaned) <= 8:
        return "••••"
    return f"{cleaned[:4]}…{cleaned[-4:]}"


def redact_secrets_from_text(text: str) -> str:
    """Scrub API-key-like tokens from logs or normalized error strings."""
    return _SECRET_PATTERN.sub("[REDACTED_CREDENTIAL]", text)
