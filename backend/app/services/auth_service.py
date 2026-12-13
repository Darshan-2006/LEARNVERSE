"""Authentication and user account business logic."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    decrypt_secret,
    encrypt_secret,
    hash_password,
    mask_secret,
    sanitize_user_text,
    verify_password,
)
from app.models.user import (
    RefreshToken,
    Subscription,
    User,
    UserPreference,
    UserProviderCredential,
)
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    ProviderCredentialUpsert,
    RegisterRequest,
    TokenPairResponse,
    UserPreferenceUpdate,
    UserProfileUpdate,
    UserRead,
)


def _issue_token_pair(db: Session, user: User) -> TokenPairResponse:
    settings = get_settings()
    access_token = create_access_token(
        subject=str(user.id),
        extra_claims={"email": user.email, "role": user.role},
    )
    refresh_token, jti, expires_at = create_refresh_token(subject=str(user.id))
    db.add(
        RefreshToken(
            user_id=user.id,
            jti=jti,
            expires_at=expires_at,
            revoked=False,
        )
    )
    db.commit()
    return TokenPairResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in_seconds=settings.access_token_expire_minutes * 60,
    )


def register_user(db: Session, payload: RegisterRequest) -> AuthResponse:
    normalized_email = payload.email.strip().lower()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing:
        raise ConflictError("An account with this email address already exists.")

    user = User(
        email=normalized_email,
        full_name=sanitize_user_text(payload.full_name),
        hashed_password=hash_password(payload.password),
        role="learner",
        is_active=True,
        is_verified=False,
    )
    db.add(user)
    db.flush()

    settings = get_settings()
    db.add(
        UserPreference(
            user_id=user.id,
            preferred_ai_provider=settings.default_llm_provider,
            preferred_ai_model=settings.default_llm_model,
        )
    )
    db.add(Subscription(user_id=user.id))
    db.commit()

    loaded_user = db.scalar(
        select(User)
        .options(selectinload(User.preference), selectinload(User.subscription))
        .where(User.id == user.id)
    )
    assert loaded_user is not None
    tokens = _issue_token_pair(db, loaded_user)
    return AuthResponse(user=UserRead.model_validate(loaded_user), tokens=tokens)


def authenticate_user(db: Session, payload: LoginRequest) -> AuthResponse:
    normalized_email = payload.email.strip().lower()
    user = db.scalar(
        select(User)
        .options(selectinload(User.preference), selectinload(User.subscription))
        .where(User.email == normalized_email)
    )
    if not user or not verify_password(payload.password, user.hashed_password):
        raise UnauthorizedError("Incorrect email or password.")
    if not user.is_active:
        raise UnauthorizedError("This account is currently disabled.")

    tokens = _issue_token_pair(db, user)
    return AuthResponse(user=UserRead.model_validate(user), tokens=tokens)


def refresh_session(db: Session, refresh_token_raw: str) -> TokenPairResponse:
    payload = decode_token(refresh_token_raw, expected_type="refresh")
    jti = str(payload.get("jti", ""))
    user_id = uuid.UUID(str(payload["sub"]))

    token_row = db.scalar(select(RefreshToken).where(RefreshToken.jti == jti))
    if not token_row or token_row.revoked:
        raise UnauthorizedError("Refresh token has been revoked or is invalid.")
    expires_at = token_row.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at < datetime.now(UTC):
        raise UnauthorizedError("Refresh token has expired.")

    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise UnauthorizedError("User account is unavailable.")

    token_row.revoked = True
    db.flush()
    return _issue_token_pair(db, user)


def revoke_refresh_token(db: Session, refresh_token_raw: str) -> None:
    try:
        payload = decode_token(refresh_token_raw, expected_type="refresh")
    except UnauthorizedError:
        return
    jti = str(payload.get("jti", ""))
    token_row = db.scalar(select(RefreshToken).where(RefreshToken.jti == jti))
    if token_row and not token_row.revoked:
        token_row.revoked = True
        db.commit()


def update_user_profile(db: Session, user: User, payload: UserProfileUpdate) -> User:
    if payload.full_name is not None:
        user.full_name = sanitize_user_text(payload.full_name)
    if payload.bio is not None:
        user.bio = sanitize_user_text(payload.bio)
    if payload.avatar_url is not None:
        user.avatar_url = payload.avatar_url.strip()
    db.commit()
    db.refresh(user)
    return user


def update_user_preferences(
    db: Session, user: User, payload: UserPreferenceUpdate
) -> UserPreference:
    pref = user.preference
    if pref is None:
        pref = UserPreference(user_id=user.id)
        db.add(pref)
        db.flush()

    for field_name, value in payload.model_dump(exclude_unset=True).items():
        setattr(pref, field_name, value)
    db.commit()
    db.refresh(pref)
    return pref


def load_user_provider_credentials(db: Session, user_id: uuid.UUID) -> dict[str, dict[str, object]]:
    """Decrypt stored per-user provider credentials for server-side inference only."""
    rows = db.scalars(
        select(UserProviderCredential).where(UserProviderCredential.user_id == user_id)
    ).all()
    creds: dict[str, dict[str, object]] = {}
    for row in rows:
        plain = decrypt_secret(row.encrypted_api_key) if row.encrypted_api_key else None
        creds[row.provider] = {
            "api_key": plain,
            "key_hint": row.key_hint,
            "base_url": row.base_url,
            "custom_model": row.custom_model,
            "is_active": row.is_active,
        }
    return creds


def upsert_user_provider_credential(
    db: Session, user: User, payload: ProviderCredentialUpsert
) -> UserProviderCredential:
    existing = db.scalar(
        select(UserProviderCredential).where(
            UserProviderCredential.user_id == user.id,
            UserProviderCredential.provider == payload.provider,
        )
    )
    if existing:
        if payload.api_key is not None and payload.api_key.strip():
            existing.encrypted_api_key = encrypt_secret(payload.api_key)
            existing.key_hint = mask_secret(payload.api_key)
        if payload.base_url is not None:
            existing.base_url = payload.base_url.strip() or None
        if payload.custom_model is not None:
            existing.custom_model = payload.custom_model.strip() or None
        existing.is_active = payload.is_active
        db.commit()
        db.refresh(existing)
        return existing

    raw_key = (payload.api_key or "").strip()
    cred = UserProviderCredential(
        user_id=user.id,
        provider=payload.provider,
        encrypted_api_key=encrypt_secret(raw_key) if raw_key else "",
        key_hint=mask_secret(raw_key) if raw_key else "local",
        base_url=payload.base_url.strip() if payload.base_url else None,
        custom_model=payload.custom_model.strip() if payload.custom_model else None,
        is_active=payload.is_active,
    )
    db.add(cred)
    db.commit()
    db.refresh(cred)
    return cred


def delete_user_provider_credential(db: Session, user: User, provider: str) -> None:
    existing = db.scalar(
        select(UserProviderCredential).where(
            UserProviderCredential.user_id == user.id,
            UserProviderCredential.provider == provider,
        )
    )
    if existing:
        db.delete(existing)
        db.commit()
