from datetime import datetime, timezone
from typing import Any, List, Optional

from bson import ObjectId
from pydantic import BaseModel, EmailStr, Field, GetCoreSchemaHandler
from pydantic_core import core_schema

from app import config


def utc_now() -> datetime:
    """Return current UTC time with timezone info"""
    return datetime.now(timezone.utc)


class PyObjectId(ObjectId):
    """Custom ObjectId type for Pydantic models"""

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source_type: Any, handler: GetCoreSchemaHandler
    ) -> core_schema.CoreSchema:
        def validate(v: Any) -> ObjectId:
            if not ObjectId.is_valid(v):
                raise ValueError("Invalid ObjectId")
            return ObjectId(v)

        return core_schema.json_or_python_schema(
            python_schema=core_schema.no_info_plain_validator_function(validate),
            json_schema=core_schema.str_schema(),
            serialization=core_schema.plain_serializer_function_ser_schema(
                lambda x: str(x)
            ),
        )


class UserModel(BaseModel):
    """MongoDB User document model - Auth data only"""

    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    email: Optional[EmailStr] = None
    email_verified: bool = False
    phone_number: Optional[str] = None  # Main phone for auth
    phone_verified: bool = False
    password_hash: str
    roles: List[str] = Field(default_factory=lambda: ["user"])
    is_suspended: bool = False
    created_at: datetime = Field(default_factory=utc_now)
    last_login: Optional[datetime] = None

    # Verification codes (stored temporarily)
    email_verification_code: Optional[str] = None
    email_verification_expires: Optional[datetime] = None
    phone_verification_code: Optional[str] = None
    phone_verification_expires: Optional[datetime] = None
    country_code: Optional[str] = config.DEFAULT_COUNTRY_CODE

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class ProfileModel(BaseModel):
    """MongoDB Profile document model - Separate from auth"""

    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    user_id: str  # Reference to UserModel._id
    username: Optional[str] = None  # Unique username
    name: Optional[str] = None
    profile_image_url: Optional[str] = None
    secondary_phones: List[dict] = Field(
        default_factory=list
    )  # [{number, verified, platforms}]
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class SessionModel(BaseModel):
    """MongoDB Session document model"""

    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    session_id: str  # JWT jti claim
    user_id: str  # Reference to user
    refresh_token_jti: str  # Refresh token jti
    device: Optional[str] = None
    ip: Optional[str] = None
    location: Optional[str] = None
    user_agent: Optional[str] = None
    created_at: datetime = Field(default_factory=utc_now)
    last_used: datetime = Field(default_factory=utc_now)
    expires_at: datetime
    revoked: bool = False
    revoked_at: Optional[datetime] = None

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class RefreshTokenModel(BaseModel):
    """Track refresh tokens for rotation"""

    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    jti: str  # Unique token ID
    user_id: str
    session_id: str
    parent_jti: Optional[str] = None  # For token rotation tracking
    created_at: datetime = Field(default_factory=utc_now)
    expires_at: datetime
    revoked: bool = False
    revoked_at: Optional[datetime] = None
    used: bool = False  # Mark as used when rotated
    used_at: Optional[datetime] = None

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
