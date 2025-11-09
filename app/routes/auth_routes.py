import os

from fastapi import (APIRouter, Depends, HTTPException, Request, Response,
                     status)

from app import config, dependencies, schemas, utils
from app.models import UserModel
from app.repositories.auth_repository import AuthRepository
from app.repositories.sessions_repository import SessionsRepository
from app.security import (create_access_token, create_refresh_token,
                          decode_token)
from app.services import email, sms

router = APIRouter(prefix="", tags=["auth"])


@router.post(
    "/register-email",
    response_model=schemas.UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_email(
    data: schemas.UserCreateEmail,
    auth_repo: AuthRepository = Depends(lambda: AuthRepository()),
):
    """Register a new user with email"""
    try:
        user = await auth_repo.create_user_with_email(
            data.email, data.password.get_secret_value()
        )
        return utils.user_model_to_response(user)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.post(
    "/register-phone",
    response_model=schemas.UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_phone(
    data: schemas.UserCreatePhone,
    auth_repo: AuthRepository = Depends(lambda: AuthRepository()),
):
    """Register a new user with phone number"""
    try:
        user = await auth_repo.create_user_with_phone(
            data.phone_number,
            data.password.get_secret_value(),
            country_code=data.country_code,
        )
        return utils.user_model_to_response(user)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.post("/login", response_model=schemas.TokenResponse)
async def login(
    data: schemas.LoginRequest,
    response: Response,
    request: Request,
    auth_repo: AuthRepository = Depends(lambda: AuthRepository()),
    sessions_repo: SessionsRepository = Depends(lambda: SessionsRepository()),
):
    """Login and issue tokens"""
    try:
        user = await auth_repo.authenticate_user(
            data.identifier,
            data.password.get_secret_value(),
            data.country_code or config.DEFAULT_COUNTRY_CODE,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
        )

    # Update last login
    await auth_repo.update_last_login(str(user.id))

    # Get device info
    device, ip, user_agent = utils.get_device_info(request)

    # Create session
    session, refresh_jti = await sessions_repo.create_session(
        user_id=str(user.id), device=device, ip=ip, user_agent=user_agent
    )

    # Generate tokens
    access_token = create_access_token(str(user.id), session.session_id, user.roles)
    refresh_token = create_refresh_token(str(user.id), session.session_id, refresh_jti)

    # Set refresh token as HTTP-only cookie
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=True,
        samesite="strict",
        max_age=config.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path="/refresh",
    )

    # Get active sessions count
    active_sessions = await sessions_repo.count_active_sessions(str(user.id))

    return schemas.TokenResponse(
        access_token=access_token,
        token_type=schemas.TokenType.bearer,
        expires_in=config.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=utils.user_model_to_response(user, active_sessions),
    )


@router.post("/send-verification-email")
async def send_verification_email(
    user_session: tuple[UserModel, str] = Depends(dependencies.get_current_user),
    auth_repo: AuthRepository = Depends(lambda: AuthRepository()),
):
    """Request email verification code"""
    user, _ = user_session

    if not user.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="User has no email address"
        )

    if user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Email is already verified"
        )

    code = await auth_repo.generate_email_verification_code(str(user.id))
    if email.send_verification_email(code, user.email):
        return {"message": "A 6-digit verification code has been sent to your email."}

    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Faild to send Verification code. try again later",
    )


@router.post("/verify-email")
async def verify_email(
    data: schemas.VerificationCodeSubmit,
    user_session: tuple[UserModel, str] = Depends(dependencies.get_current_user),
    auth_repo: AuthRepository = Depends(lambda: AuthRepository()),
):
    """Verify email with 6-digit code"""
    user, _ = user_session

    success = await auth_repo.verify_email_code(str(user.id), data.code)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification code",
        )

    return {"message": "Email verified successfully."}


@router.post("/send-verification-phone")
async def send_verification_phone(
    user_session: tuple[UserModel, str] = Depends(dependencies.get_current_user),
    auth_repo: AuthRepository = Depends(lambda: AuthRepository()),
):
    """Request phone verification code"""
    user, _ = user_session

    if not user.phone_number:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="User has no phone number"
        )

    if user.phone_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Phone is already verified"
        )

    code = await auth_repo.generate_phone_verification_code(str(user.id))

    if sms.send_verification_phone(code, user.phone_number):
        return {"message": "A 6-digit verification code has been sent to your phone."}

    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Faild to send Verification code. try again later",
    )


@router.post("/verify-phone")
async def verify_phone(
    data: schemas.VerificationCodeSubmit,
    user_session: tuple[UserModel, str] = Depends(dependencies.get_current_user),
    auth_repo: AuthRepository = Depends(lambda: AuthRepository()),
):
    """Verify phone with 6-digit code"""
    user, _ = user_session

    success = await auth_repo.verify_phone_code(str(user.id), data.code)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification code",
        )

    return {"message": "Phone verified successfully."}


@router.post("/refresh", response_model=schemas.TokenResponseMinimal)
async def refresh_token(
    request: Request,
    response: Response,
    auth_repo: AuthRepository = Depends(lambda: AuthRepository()),
    sessions_repo: SessionsRepository = Depends(lambda: SessionsRepository()),
):
    """Refresh access token using refresh token from cookie"""
    refresh_token = request.cookies.get("refresh_token")

    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token not found"
        )

    # Decode refresh token
    payload = decode_token(refresh_token)

    # Validate token type
    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type"
        )

    user_id = payload.get("sub")
    session_id = payload.get("session_id")
    refresh_jti = payload.get("jti")

    if not user_id or not session_id or not refresh_jti:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload"
        )

    # Validate refresh token in database
    token_model = await sessions_repo.validate_refresh_token(refresh_jti)
    if not token_model:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token is invalid or expired",
        )

    # Validate session
    if not await sessions_repo.validate_session(session_id):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Session has been revoked"
        )

    # Get user
    user = await auth_repo.find_user_by_id(user_id)
    if not user or user.is_suspended:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or suspended",
        )

    # Rotate refresh token (optional, based on config)
    ENABLE_REFRESH_TOKEN_ROTATION = (
        os.getenv("ENABLE_REFRESH_TOKEN_ROTATION", "true").lower() == "true"
    )

    if ENABLE_REFRESH_TOKEN_ROTATION:
        new_refresh_jti = await sessions_repo.rotate_refresh_token(
            refresh_jti, session_id, user_id
        )
        new_refresh_token = create_refresh_token(user_id, session_id, new_refresh_jti)

        # Set new refresh token cookie
        response.set_cookie(
            key="refresh_token",
            value=new_refresh_token,
            httponly=True,
            secure=True,
            samesite="strict",
            max_age=config.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
            path="/refresh",
        )

    # Create new access token
    access_token = create_access_token(user_id, session_id, user.roles)

    return schemas.TokenResponseMinimal(
        access_token=access_token,
        token_type=schemas.TokenType.bearer,
        expires_in=config.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/logout")
async def logout(
    response: Response,
    user_session: tuple[UserModel, str] = Depends(dependencies.get_current_user),
    sessions_repo: SessionsRepository = Depends(lambda: SessionsRepository()),
):
    """Logout current session"""
    _, session_id = user_session

    # Revoke current session
    await sessions_repo.revoke_session(session_id)

    # Clear refresh token cookie
    response.delete_cookie(key="refresh_token", path="/refresh")

    return {"message": "Logged out successfully", "revoked_sessions": 1}


@router.post("/logout-all")
async def logout_all(
    response: Response,
    user_session: tuple[UserModel, str] = Depends(dependencies.get_current_user),
    sessions_repo: SessionsRepository = Depends(lambda: SessionsRepository()),
):
    """Logout from all devices"""
    user, _ = user_session

    # Revoke all user sessions
    count = await sessions_repo.revoke_all_user_sessions(str(user.id))

    # Clear refresh token cookie
    response.delete_cookie(key="refresh_token", path="/refresh")

    return {"message": "All sessions revoked", "revoked_count": count}


@router.get("/me", response_model=schemas.UserResponse)
async def get_me(
    user_session: tuple[UserModel, str] = Depends(dependencies.get_current_user),
    sessions_repo: SessionsRepository = Depends(lambda: SessionsRepository()),
):
    """Get current user authentication info"""
    user, _ = user_session
    active_sessions = await sessions_repo.count_active_sessions(str(user.id))
    return utils.user_model_to_response(user, active_sessions)


@router.get("/public-key", response_model=schemas.PublicKeyResponse)
async def get_public_key():
    """Get the public key for JWT token verification by gateway services"""
    return schemas.PublicKeyResponse(
        public_key=config.JWT_PUBLIC_KEY,
        kid=config.JWT_KID,
        algorithm=config.JWT_ALGORITHM
    )
