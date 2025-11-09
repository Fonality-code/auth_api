from app.db import db
from app.models import ProfileModel


class ProfileRepository:
    """Repository for profile operations"""

    def __init__(self):
        self.profiles = db.profiles

    async def create_indexes(self):
        """Create necessary indexes for the profiles collection"""
        await self.profiles.create_index("username", unique=True, sparse=True)
        await self.profiles.create_index("name", unique=False, sparse=True)
        await self.profiles.create_index("user_id", unique=True, sparse=True)

    async def get_profile_with_username(self, username: str) -> ProfileModel:
        profile = await self.profiles.find_one({"username": username})
        if not profile:
            raise ValueError("Profile dose not exist")
        return ProfileModel(**profile)

    async def create_profile(
        self,
        user_id: str,
        name: str,
        username: str | None = None,
        profile_image_url: str | None = None,
        secondary_phones: list | None = None,
    ):
        """create users profile"""
        existing = await self.profiles.find_one({"user_id": user_id})
        if existing:
            raise ValueError("Profile already exist")

        if username:
            try:
                await self.get_profile_with_username(username)
                raise ValueError("username is already taken")
            except ValueError as e:
                if "Profile does not exist" not in str(e):
                    raise e

        profile_data = {
            "username": username,
            "name": name,
            "profile_image_url": profile_image_url,
            "user_id": user_id,
        }

        if secondary_phones is not None:
            profile_data["secondary_phones"] = secondary_phones

        result = await self.profiles.insert_one(profile_data)
        profile_data["_id"] = result.inserted_id

        return ProfileModel(**profile_data)

    async def get_user_profile(self, user_id: str) -> ProfileModel:
        """Get user profile"""
        profile_doc = await self.profiles.find_one({"user_id": user_id})

        if not profile_doc:
            raise ValueError("Profile does not exist")

        return ProfileModel(**profile_doc)

    async def update_profile(
        self,
        user_id: str,
        username: str | None = None,
        name: str | None = None,
        profile_image_url: str | None = None,
        secondary_phones: list | None = None,
    ) -> ProfileModel:
        """Update user profile"""
        update_data = {}

        if username is not None:
            # Check if username is already taken by another user
            existing = await self.profiles.find_one(
                {"username": username, "user_id": {"$ne": user_id}}
            )
            if existing:
                raise ValueError("Username is already taken")
            update_data["username"] = username

        if name is not None:
            update_data["name"] = name

        if profile_image_url is not None:
            update_data["profile_image_url"] = profile_image_url

        if secondary_phones is not None:
            update_data["secondary_phones"] = secondary_phones

        if update_data:
            from datetime import datetime, timezone

            update_data["updated_at"] = datetime.now(timezone.utc)

            await self.profiles.update_one({"user_id": user_id}, {"$set": update_data})

        return await self.get_user_profile(user_id)
