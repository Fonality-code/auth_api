from datetime import timezone
from typing import Optional

from fastapi import Request

from app.models import ProfileModel, UserModel
from app.schemas import ProfileResponse, UserResponse


def user_model_to_response(user: UserModel, active_sessions: int = 0) -> UserResponse:
    """Convert UserModel to UserResponse schema"""
    # Ensure datetime objects are timezone-aware (assume UTC if no timezone)
    created_at = (
        user.created_at.replace(tzinfo=timezone.utc)
        if user.created_at and user.created_at.tzinfo is None
        else user.created_at
    )
    last_login = (
        user.last_login.replace(tzinfo=timezone.utc)
        if user.last_login and user.last_login.tzinfo is None
        else user.last_login
    )

    return UserResponse(
        user_id=str(user.id),
        email=user.email,
        country_code=user.country_code,
        email_verified=user.email_verified,
        phone_number=user.phone_number,
        phone_verified=user.phone_verified,
        is_suspended=user.is_suspended,
        roles=user.roles,
        created_at=created_at,
        last_login=last_login,
        active_sessions=active_sessions,
    )


def profile_model_to_response(profile: ProfileModel) -> ProfileResponse:
    return ProfileResponse(
        user_id=profile.user_id,
        name=profile.name,
        username=profile.username,
        profile_image_url=profile.profile_image_url,
        secondary_phones=profile.secondary_phones,
    )


def get_device_info(
    request: Request,
) -> tuple[Optional[str], Optional[str], Optional[str]]:
    """Extract device, IP, and user agent from request"""
    user_agent = request.headers.get("user-agent", "Unknown")
    ip = request.client.host if request.client else None
    device = user_agent[:100] if user_agent else None  # Truncate for storage
    return device, ip, user_agent
