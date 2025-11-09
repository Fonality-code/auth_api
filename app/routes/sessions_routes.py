from datetime import timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from app import dependencies
from app.models import SessionModel, UserModel
from app.repositories.sessions_repository import SessionsRepository
from app.schemas import SessionInfo

router = APIRouter(prefix="/sessions", tags=["sessions"])


def session_model_to_info(
    session: SessionModel, current_session_id: str
) -> SessionInfo:
    """Convert SessionModel to SessionInfo schema"""
    # Convert naive datetime to timezone-aware datetime (UTC)
    created_at_aware = (
        session.created_at.replace(tzinfo=timezone.utc) if session.created_at else None
    )
    last_used_aware = (
        session.last_used.replace(tzinfo=timezone.utc) if session.last_used else None
    )

    return SessionInfo(
        session_id=session.session_id,
        device=session.device,
        ip=session.ip,
        location=session.location,
        created_at=created_at_aware,
        last_used=last_used_aware,
        current=(session.session_id == current_session_id),
    )


@router.get("", response_model=List[SessionInfo])
async def list_sessions(
    user_session: tuple[UserModel, str] = Depends(dependencies.get_current_user),
    sessions_repo: SessionsRepository = Depends(lambda: SessionsRepository()),
):
    """List all active sessions for the current user"""
    user, current_session_id = user_session

    # Get all active sessions
    sessions = await sessions_repo.list_user_sessions(str(user.id))

    # Convert to SessionInfo objects
    return [session_model_to_info(session, current_session_id) for session in sessions]


@router.delete("/{session_id}")
async def revoke_session(
    session_id: str,
    user_session: tuple[UserModel, str] = Depends(dependencies.get_current_user),
    sessions_repo: SessionsRepository = Depends(lambda: SessionsRepository()),
):
    """Revoke a specific session"""
    user, current_session_id = user_session

    # Get the session to verify it belongs to the user
    session = await sessions_repo.get_session_by_id(session_id)

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Session not found"
        )

    # Verify the session belongs to the current user
    if session.user_id != str(user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to revoke this session",
        )

    # Don't allow revoking the current session through this endpoint
    # (use /logout instead for better UX)
    if session_id == current_session_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Use /logout endpoint to revoke current session",
        )

    # Revoke the session
    success = await sessions_repo.revoke_session(session_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found or already revoked",
        )

    return {"message": "Session revoked"}
