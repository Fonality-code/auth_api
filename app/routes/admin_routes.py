from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app import dependencies, models, schemas, utils
from app.repositories.admin_repository import AdminRepository
from app.repositories.sessions_repository import SessionsRepository

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=List[schemas.UserResponse])
async def list_users(
    email: Optional[str] = Query(None, description="Filter by email address"),
    phone: Optional[str] = Query(None, description="Filter by main phone number"),
    username: Optional[str] = Query(None, description="Filter by username"),
    role: Optional[str] = Query(None, description="Filter by role (e.g., 'admin', 'user')"),
    is_suspended: Optional[bool] = Query(None, description="Filter by suspension status"),
    limit: int = Query(20, description="Pagination limit"),
    offset: int = Query(0, description="Pagination offset"),
    admin_session: tuple[models.UserModel, str] = Depends(dependencies.get_current_admin_user),
    admin_repo: AdminRepository = Depends(lambda: AdminRepository()),
    sessions_repo: SessionsRepository = Depends(lambda: SessionsRepository()),
):
    """List and filter users"""
    users = await admin_repo.list_users(
        email=email,
        phone=phone,
        username=username,
        role=role,
        is_suspended=is_suspended,
        limit=limit,
        offset=offset,
    )

    # Get active session counts for each user
    user_responses = []
    for user in users:
        active_sessions = await sessions_repo.count_active_sessions(str(user.id))
        user_responses.append(utils.user_model_to_response(user, active_sessions))

    return user_responses


@router.get("/users/{user_id}", response_model=schemas.UserResponse)
async def get_user_by_id(
    user_id: str,
    admin_session: tuple[models.UserModel, str] = Depends(dependencies.get_current_admin_user),
    admin_repo: AdminRepository = Depends(lambda: AdminRepository()),
    sessions_repo: SessionsRepository = Depends(lambda: SessionsRepository()),
):
    """Get user details by ID"""
    user = await admin_repo.get_user_by_id(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    active_sessions = await sessions_repo.count_active_sessions(str(user.id))
    return utils.user_model_to_response(user, active_sessions)


@router.put("/users/{user_id}", response_model=schemas.UserResponse)
async def admin_update_user(
    user_id: str,
    data: schemas.AdminUserUpdate,
    admin_session: tuple[models.UserModel, str] = Depends(dependencies.get_current_admin_user),
    admin_repo: AdminRepository = Depends(lambda: AdminRepository()),
    sessions_repo: SessionsRepository = Depends(lambda: SessionsRepository()),
):
    """Update user's administrative details"""
    user = await admin_repo.update_user_admin(
        user_id=user_id,
        roles=data.roles,
        email_verified=data.email_verified,
        phone_verified=data.phone_verified,
        is_suspended=data.is_suspended,
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    # If user was suspended, revoke all their sessions
    if data.is_suspended is True:
        await sessions_repo.revoke_all_user_sessions(user_id)

    active_sessions = await sessions_repo.count_active_sessions(str(user.id))
    return utils.user_model_to_response(user, active_sessions)


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: str,
    admin_session: tuple[models.UserModel, str] = Depends(dependencies.get_current_admin_user),
    admin_repo: AdminRepository = Depends(lambda: AdminRepository()),
):
    """Delete a user account"""
    success = await admin_repo.delete_user(user_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )


@router.post("/users/{user_id}/suspend")
async def suspend_user(
    user_id: str,
    admin_session: tuple[models.UserModel, str] = Depends(dependencies.get_current_admin_user),
    admin_repo: AdminRepository = Depends(lambda: AdminRepository()),
):
    """Suspend a user account"""
    success = await admin_repo.suspend_user(user_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    return {"message": "User suspended successfully."}


@router.post("/users/{user_id}/unsuspend")
async def unsuspend_user(
    user_id: str,
    admin_session: tuple[models.UserModel, str] = Depends(dependencies.get_current_admin_user),
    admin_repo: AdminRepository = Depends(lambda: AdminRepository()),
):
    """Re-activate a suspended user account"""
    success = await admin_repo.unsuspend_user(user_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    return {"message": "User unsuspended successfully."}
