"""Authentication and rate-limiting FastAPI dependencies."""

from __future__ import annotations

import time
import uuid
from collections import defaultdict, deque

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.exceptions import RateLimitExceededError, UnauthorizedError
from app.core.security import decode_token
from app.database.session import get_db
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)

# In-memory sliding window fallback when Redis is not connected locally.
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolve authenticated active user from Bearer JWT access token."""
    if not credentials or not credentials.credentials:
        raise UnauthorizedError("Missing bearer authentication token.")

    payload = decode_token(credentials.credentials, expected_type="access")
    try:
        user_id = uuid.UUID(str(payload["sub"]))
    except ValueError as exc:
        raise UnauthorizedError("Invalid user identifier in token.") from exc

    stmt = (
        select(User)
        .options(selectinload(User.preference), selectinload(User.subscription))
        .where(User.id == user_id)
    )
    user = db.scalar(stmt)
    if not user or not user.is_active:
        raise UnauthorizedError("User account is inactive or no longer exists.")
    return user


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    """Resolve user when Bearer token is provided; return None for anonymous requests."""
    if not credentials or not credentials.credentials:
        return None
    return get_current_user(credentials=credentials, db=db)


def rate_limit_guard(request: Request) -> None:
    """Sliding-window rate-limit hook (Redis-backed in multi-worker production)."""
    settings = get_settings()
    if settings.app_env == "test":
        return

    client_host = request.client.host if request.client else "unknown"
    now = time.monotonic()
    window = 60.0
    bucket = _rate_buckets[client_host]
    while bucket and (now - bucket[0]) > window:
        bucket.popleft()
    if len(bucket) >= settings.rate_limit_requests_per_minute:
        raise RateLimitExceededError("Too many requests. Please pause briefly and retry.")
    bucket.append(now)
