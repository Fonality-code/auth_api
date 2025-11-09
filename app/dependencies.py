from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials

from app.models import UserModel
from app.repositories.auth_repository import AuthRepository
from app.repositories.sessions_repository import SessionsRepository
from app.security import decode_token, security


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_repo: AuthRepository = Depends(lambda: AuthRepository()),
    sessions_repo: SessionsRepository = Depends(lambda: SessionsRepository()),
) -> tuple[UserModel, str]:
    """Dependency to get current authenticated user"""
    token = credentials.credentials
    payload = decode_token(token)

    # Validate token type
    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type"
        )

    user_id = payload.get("sub")
    session_id = payload.get("session_id")

    if not user_id or not session_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload"
        )

    # Validate session
    if not await sessions_repo.validate_session(session_id):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has been revoked or expired",
        )

    # Get user
    user = await auth_repo.find_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found"
        )

    if user.is_suspended:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Account is suspended"
        )

    # Update session last used
    await sessions_repo.update_session_last_used(session_id)

    return user, session_id


async def get_current_admin_user(
    user_session: tuple[UserModel, str] = Depends(get_current_user),
) -> tuple[UserModel, str]:
    """Dependency to get current authenticated admin user"""
    user, session_id = user_session

    if "admin" not in user.roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to perform this action"
        )

    return user, session_id
