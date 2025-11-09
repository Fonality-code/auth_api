from typing import List, Optional

from bson import ObjectId

from app.db import db
from app.models import UserModel


class AdminRepository:
    """Repository for admin operations on users"""

    def __init__(self):
        self.users = db.users
        self.profiles = db.profiles
        self.sessions = db.sessions

    async def list_users(
        self,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        username: Optional[str] = None,
        role: Optional[str] = None,
        is_suspended: Optional[bool] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> List[UserModel]:
        """List and filter users with pagination"""
        query = {}

        if email:
            query["email"] = {"$regex": email, "$options": "i"}
        if phone:
            query["phone_number"] = {"$regex": phone, "$options": "i"}
        if role:
            query["roles"] = role
        if is_suspended is not None:
            query["is_suspended"] = is_suspended

        # If username filter is provided, we need to join with profiles
        if username:
            # Find profile IDs matching username
            profile_cursor = self.profiles.find(
                {"username": {"$regex": username, "$options": "i"}},
                {"user_id": 1}
            )
            user_ids = [profile["user_id"] async for profile in profile_cursor]
            if user_ids:
                query["_id"] = {"$in": [ObjectId(uid) for uid in user_ids]}
            else:
                # No matching usernames found
                return []

        cursor = self.users.find(query).skip(offset).limit(limit)
        users = []
        async for user_doc in cursor:
            users.append(UserModel(**user_doc))

        return users

    async def get_user_by_id(self, user_id: str) -> Optional[UserModel]:
        """Get user by ID"""
        try:
            user_doc = await self.users.find_one({"_id": ObjectId(user_id)})
            if user_doc:
                return UserModel(**user_doc)
            return None
        except Exception:
            return None

    async def update_user_admin(
        self,
        user_id: str,
        roles: Optional[List[str]] = None,
        email_verified: Optional[bool] = None,
        phone_verified: Optional[bool] = None,
        is_suspended: Optional[bool] = None,
    ) -> Optional[UserModel]:
        """Update user's administrative details"""
        try:
            update_data = {}

            if roles is not None:
                update_data["roles"] = roles
            if email_verified is not None:
                update_data["email_verified"] = email_verified
            if phone_verified is not None:
                update_data["phone_verified"] = phone_verified
            if is_suspended is not None:
                update_data["is_suspended"] = is_suspended

            if update_data:
                result = await self.users.update_one(
                    {"_id": ObjectId(user_id)},
                    {"$set": update_data}
                )

                if result.modified_count > 0:
                    return await self.get_user_by_id(user_id)

            return None
        except Exception:
            return None

    async def delete_user(self, user_id: str) -> bool:
        """Delete a user and related data"""
        try:
            # Delete user's profile
            await self.profiles.delete_many({"user_id": user_id})

            # Delete user's sessions
            await self.sessions.delete_many({"user_id": user_id})

            # Delete the user
            result = await self.users.delete_one({"_id": ObjectId(user_id)})

            return result.deleted_count > 0
        except Exception:
            return False

    async def suspend_user(self, user_id: str) -> bool:
        """Suspend a user account"""
        try:
            result = await self.users.update_one(
                {"_id": ObjectId(user_id)},
                {"$set": {"is_suspended": True}}
            )

            # Also revoke all active sessions
            if result.modified_count > 0:
                await self.sessions.update_many(
                    {"user_id": user_id, "revoked": False},
                    {"$set": {"revoked": True, "revoked_at": ObjectId().generation_time}}
                )

            return result.modified_count > 0
        except Exception:
            return False

    async def unsuspend_user(self, user_id: str) -> bool:
        """Re-activate a suspended user account"""
        try:
            result = await self.users.update_one(
                {"_id": ObjectId(user_id)},
                {"$set": {"is_suspended": False}}
            )

            return result.modified_count > 0
        except Exception:
            return False
