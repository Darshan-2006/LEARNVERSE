"""User profile, preferences, encrypted provider credentials, and subscription routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.database.session import get_db
from app.integrations.ai_provider import list_provider_statuses
from app.models.user import User
from app.schemas.auth import (
    ModelDescriptorRead,
    ProviderCredentialUpsert,
    ProviderStatusRead,
    SubscriptionRead,
    UserPreferenceRead,
    UserPreferenceUpdate,
    UserProfileUpdate,
    UserRead,
)
from app.schemas.common import ApiResponse
from app.services.auth_service import (
    delete_user_provider_credential,
    load_user_provider_credentials,
    update_user_preferences,
    update_user_profile,
    upsert_user_provider_credential,
)

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=ApiResponse[UserRead])
def get_profile(current_user: User = Depends(get_current_user)) -> ApiResponse[UserRead]:
    return ApiResponse(data=UserRead.model_validate(current_user))


@router.patch("/me", response_model=ApiResponse[UserRead])
def patch_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[UserRead]:
    updated = update_user_profile(db, current_user, payload)
    return ApiResponse(data=UserRead.model_validate(updated), message="Profile updated.")


@router.get("/me/preferences", response_model=ApiResponse[UserPreferenceRead])
def get_preferences(
    current_user: User = Depends(get_current_user),
) -> ApiResponse[UserPreferenceRead]:
    assert current_user.preference is not None
    return ApiResponse(data=UserPreferenceRead.model_validate(current_user.preference))


@router.patch("/me/preferences", response_model=ApiResponse[UserPreferenceRead])
def patch_preferences(
    payload: UserPreferenceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[UserPreferenceRead]:
    pref = update_user_preferences(db, current_user, payload)
    return ApiResponse(data=UserPreferenceRead.model_validate(pref), message="Preferences saved.")


@router.get("/me/providers", response_model=ApiResponse[list[ProviderStatusRead]])
def list_user_providers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[list[ProviderStatusRead]]:
    creds = load_user_provider_credentials(db, current_user.id)
    statuses = list_provider_statuses(user_credentials=creds)
    payload = [
        ProviderStatusRead(
            id=p.id,
            display_name=p.display_name,
            configured=p.configured,
            config_source=p.config_source,
            key_hint=p.key_hint,
            base_url=p.base_url,
            requires_api_key=p.requires_api_key,
            models=[
                ModelDescriptorRead(
                    provider=m.provider,
                    model=m.model,
                    display_name=m.display_name,
                    supports_streaming=m.supports_streaming,
                    supports_tools=m.supports_tools,
                    context_window=m.context_window,
                )
                for m in p.models
            ],
        )
        for p in statuses
    ]
    return ApiResponse(data=payload)


@router.put("/me/providers", response_model=ApiResponse[dict[str, object]])
def save_user_provider_credential(
    payload: ProviderCredentialUpsert,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, object]]:
    row = upsert_user_provider_credential(db, current_user, payload)
    return ApiResponse(
        data={
            "provider": row.provider,
            "key_hint": row.key_hint,
            "base_url": row.base_url,
            "custom_model": row.custom_model,
            "is_active": row.is_active,
        },
        message=f"Credential for '{row.provider}' saved securely.",
    )


@router.delete("/me/providers/{provider}", response_model=ApiResponse[dict[str, bool]])
def remove_user_provider_credential(
    provider: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, bool]]:
    delete_user_provider_credential(db, current_user, provider)
    return ApiResponse(data={"deleted": True}, message=f"Removed custom credential for {provider}.")


@router.get("/me/subscription", response_model=ApiResponse[SubscriptionRead])
def get_subscription(
    current_user: User = Depends(get_current_user),
) -> ApiResponse[SubscriptionRead]:
    assert current_user.subscription is not None
    return ApiResponse(data=SubscriptionRead.model_validate(current_user.subscription))
