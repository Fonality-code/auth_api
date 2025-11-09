import secrets
from datetime import datetime, timedelta, timezone
from typing import List, Optional

import bcrypt
from bson import ObjectId

from app import config
from app.db import db
from app.models import UserModel


class AuthRepository:
    """Repository for authentication operations"""

    def __init__(self):
        self.users = db.users

    async def create_indexes(self):
        """Create necessary indexes for the users collection"""
        await self.users.create_index("email", unique=True, sparse=True)
        await self.users.create_index("phone_number", unique=True, sparse=True)
        await self.users.create_index(
            "email_verification_expires", expireAfterSeconds=0
        )
        await self.users.create_index(
            "phone_verification_expires", expireAfterSeconds=0
        )

    def hash_password(self, password: str) -> str:
        """Hash a password using bcrypt"""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

    def verify_password(self, password: str, password_hash: str) -> bool:
        """Verify a password against its hash"""
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))

    async def create_user_with_email(
        self, email: str, password: str, roles: List[str] = ["user"]
    ) -> UserModel:
        """Create a new user with email"""
        # Check if email already exists
        existing = await self.users.find_one({"email": email})
        if existing:
            raise ValueError("Email already registered")

        user_data = {
            "email": email,
            "email_verified": False,
            "password_hash": self.hash_password(password),
            "roles": roles,
            "is_suspended": False,
            "created_at": datetime.now(timezone.utc),
        }

        result = await self.users.insert_one(user_data)
        user_data["_id"] = result.inserted_id
        return UserModel(**user_data)

    async def create_user_with_phone(
        self,
        phone_number: str,
        password: str,
        country_code: str = config.DEFAULT_COUNTRY_CODE,
        roles: List[str] = ["user"],
    ) -> UserModel:
        """Create a new user with phone number"""
        # Check if phone already exists
        existing = await self.users.find_one({"phone_number": phone_number})
        if existing:
            raise ValueError("Phone number already registered")

        user_data = {
            "phone_number": phone_number,
            "phone_verified": False,
            "country_code": country_code,
            "password_hash": self.hash_password(password),
            "roles": roles,
            "is_suspended": False,
            "created_at": datetime.now(timezone.utc),
        }

        result = await self.users.insert_one(user_data)
        user_data["_id"] = result.inserted_id
        return UserModel(**user_data)

    async def find_user_by_identifier(
        self, identifier: str, country_code: str = config.DEFAULT_COUNTRY_CODE
    ) -> Optional[UserModel]:
        """Find user by email, username, or phone number"""
        # Try email first
        user_doc = await self.users.find_one({"email": identifier})
        if user_doc:
            return UserModel(**user_doc)

        # Try phone number
        user_doc = await self.users.find_one(
            {"phone_number": identifier, "country_code": country_code}
        )
        if user_doc:
            return UserModel(**user_doc)

        return None

    async def find_user_by_id(self, user_id: str) -> Optional[UserModel]:
        """Find user by ID"""
        user_doc = await self.users.find_one({"_id": ObjectId(user_id)})
        if user_doc:
            return UserModel(**user_doc)
        return None

    async def update_last_login(self, user_id: str):
        """Update user's last login timestamp"""
        await self.users.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"last_login": datetime.now(timezone.utc)}},
        )

    async def generate_email_verification_code(self, user_id: str) -> str:
        """Generate and store a 6-digit email verification code"""
        code = "".join([str(secrets.randbelow(10)) for _ in range(6)])
        expires = datetime.now(timezone.utc) + timedelta(minutes=15)

        await self.users.update_one(
            {"_id": ObjectId(user_id)},
            {
                "$set": {
                    "email_verification_code": code,
                    "email_verification_expires": expires,
                }
            },
        )

        return code

    async def generate_phone_verification_code(self, user_id: str) -> str:
        """Generate and store a 6-digit phone verification code"""
        code = "".join([str(secrets.randbelow(10)) for _ in range(6)])
        expires = datetime.now(timezone.utc) + timedelta(minutes=15)

        await self.users.update_one(
            {"_id": ObjectId(user_id)},
            {
                "$set": {
                    "phone_verification_code": code,
                    "phone_verification_expires": expires,
                }
            },
        )

        return code

    async def verify_email_code(self, user_id: str, code: str) -> bool:
        """Verify email verification code"""
        user = await self.find_user_by_id(user_id)
        if not user:
            return False

        # Check if code matches and hasn't expired
        if (
            user.email_verification_code == code
            and user.email_verification_expires
            and user.email_verification_expires.replace(tzinfo=timezone.utc)
            > datetime.now(timezone.utc)
        ):

            # Mark email as verified and clear verification data
            await self.users.update_one(
                {"_id": ObjectId(user_id)},
                {
                    "$set": {"email_verified": True},
                    "$unset": {
                        "email_verification_code": "",
                        "email_verification_expires": "",
                    },
                },
            )
            return True

        return False

    async def verify_phone_code(self, user_id: str, code: str) -> bool:
        """Verify phone verification code"""
        user = await self.find_user_by_id(user_id)
        if not user:
            return False

        # Check if code matches and hasn't expired
        if (
            user.phone_verification_code == code
            and user.phone_verification_expires
            and user.phone_verification_expires.replace(tzinfo=timezone.utc)
            > datetime.now(timezone.utc)
        ):

            # Mark phone as verified and clear verification data
            await self.users.update_one(
                {"_id": ObjectId(user_id)},
                {
                    "$set": {"phone_verified": True},
                    "$unset": {
                        "phone_verification_code": "",
                        "phone_verification_expires": "",
                    },
                },
            )
            return True

        return False

    async def authenticate_user(
        self,
        identifier: str,
        password: str,
        country_code: str = config.DEFAULT_COUNTRY_CODE,
    ) -> Optional[UserModel]:
        """Authenticate user with identifier and password"""
        user = await self.find_user_by_identifier(identifier, country_code)

        if not user:
            return None

        if user.is_suspended:
            raise ValueError("Account is suspended")

        if not self.verify_password(password, user.password_hash):
            return None

        return user
