import uuid
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException, status
from fastapi.security import HTTPBearer

from app import config

security = HTTPBearer()


def create_access_token(user_id: str, session_id: str, roles: list) -> str:
    """Create JWT access token"""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "session_id": session_id,
        "roles": roles,
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": now + timedelta(minutes=config.ACCESS_TOKEN_EXPIRE_MINUTES),
        "type": "access",
    }
    return jwt.encode(
        payload,
        config.JWT_PRIVATE_KEY,
        algorithm=config.JWT_ALGORITHM,
        headers={"kid": config.JWT_KID},
    )


def create_refresh_token(user_id: str, session_id: str, refresh_jti: str) -> str:
    """Create JWT refresh token"""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "session_id": session_id,
        "jti": refresh_jti,
        "iat": now,
        "exp": now + timedelta(days=config.REFRESH_TOKEN_EXPIRE_DAYS),
        "type": "refresh",
    }
    return jwt.encode(
        payload,
        config.JWT_PRIVATE_KEY,
        algorithm=config.JWT_ALGORITHM,
        headers={"kid": config.JWT_KID},
    )


def decode_token(token: str) -> dict:
    """Decode and validate JWT token"""
    try:
        payload = jwt.decode(
            token, config.JWT_PUBLIC_KEY, algorithms=[config.JWT_ALGORITHM]
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired"
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token"
        )
