from fastapi import APIRouter, Depends, HTTPException, status

from app import dependencies, models, schemas, utils
from app.repositories.profile_repository import ProfileRepository

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("/me", response_model=schemas.ProfileResponse)
async def get_me_profile(
    user_session: tuple[models.UserModel, str] = Depends(dependencies.get_current_user),
    profile_repo: ProfileRepository = Depends(lambda: ProfileRepository()),
):
    """Get current user profile"""
    user, _ = user_session
    try:
        profile = await profile_repo.get_user_profile(str(user.id))
        return utils.profile_model_to_response(profile)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Profile does not exist"
        )


@router.post("/me", response_model=schemas.ProfileResponse)
async def create_me_profile(
    data: schemas.ProfileCreate,
    user_session: tuple[models.UserModel, str] = Depends(dependencies.get_current_user),
    profile_repo: ProfileRepository = Depends(lambda: ProfileRepository()),
):
    """Create current user profile"""
    user, _ = user_session

    try:
        # Convert secondary phones from Pydantic models to dicts
        secondary_phones = None
        if data.secondary_phones is not None:
            secondary_phones = [
                {
                    "number": phone.number,
                    "verified": phone.verified or False,
                    "platforms": [p.value for p in (phone.platforms or [])],
                }
                for phone in data.secondary_phones
            ]

        profile = await profile_repo.create_profile(
            user_id=str(user.id),
            username=data.username,
            name=data.name,
            profile_image_url=(
                str(data.profile_image_url) if data.profile_image_url else None
            ),
            secondary_phones=secondary_phones,
        )

        return utils.profile_model_to_response(profile)

    except ValueError as e:
        if "Username is already taken" in str(e):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Username is already taken"
            )
        elif "Profile does not exist" in str(e):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Profile does not exist"
            )
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.put("/me", response_model=schemas.ProfileResponse)
async def update_me_profile(
    data: schemas.ProfileUpdate,
    user_session: tuple[models.UserModel, str] = Depends(dependencies.get_current_user),
    profile_repo: ProfileRepository = Depends(lambda: ProfileRepository()),
):
    """Update current user profile"""
    user, _ = user_session

    try:
        # Convert secondary phones from Pydantic models to dicts
        secondary_phones = None
        if data.secondary_phones is not None:
            secondary_phones = [
                {
                    "number": phone.number,
                    "verified": phone.verified or False,
                    "platforms": [p.value for p in (phone.platforms or [])],
                }
                for phone in data.secondary_phones
            ]

        profile = await profile_repo.update_profile(
            user_id=str(user.id),
            username=data.username,
            name=data.name,
            profile_image_url=(
                str(data.profile_image_url) if data.profile_image_url else None
            ),
            secondary_phones=secondary_phones,
        )

        return utils.profile_model_to_response(profile)

    except ValueError as e:
        if "Username is already taken" in str(e):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Username is already taken"
            )
        elif "Profile does not exist" in str(e):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Profile does not exist"
            )
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
