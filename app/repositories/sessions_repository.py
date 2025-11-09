import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from bson import ObjectId

from app.db import db
from app.models import RefreshTokenModel, SessionModel


class SessionsRepository:
    """Repository for session management"""

    def __init__(self):
        self.sessions = db.sessions
        self.refresh_tokens = db.refresh_tokens

    async def create_indexes(self):
        """Create necessary indexes"""
        await self.sessions.create_index("session_id", unique=True)
        await self.sessions.create_index("user_id")
        await self.sessions.create_index("refresh_token_jti")
        await self.sessions.create_index("expires_at", expireAfterSeconds=0)
        await self.sessions.create_index([("user_id", 1), ("revoked", 1)])

        await self.refresh_tokens.create_index("jti", unique=True)
        await self.refresh_tokens.create_index("user_id")
        await self.refresh_tokens.create_index("session_id")
        await self.refresh_tokens.create_index("expires_at", expireAfterSeconds=0)

    async def create_session(
        self,
        user_id: str,
        device: Optional[str] = None,
        ip: Optional[str] = None,
        location: Optional[str] = None,
        user_agent: Optional[str] = None,
        access_token_expires_minutes: int = 15,
        refresh_token_expires_days: int = 7,
    ) -> tuple[SessionModel, str]:
        """Create a new session and return session model and refresh token JTI"""
        session_id = str(uuid.uuid4())
        refresh_token_jti = str(uuid.uuid4())

        session_data = {
            "session_id": session_id,
            "user_id": user_id,
            "refresh_token_jti": refresh_token_jti,
            "device": device,
            "ip": ip,
            "location": location,
            "user_agent": user_agent,
            "created_at": datetime.now(timezone.utc),
            "last_used": datetime.now(timezone.utc),
            "expires_at": datetime.now(timezone.utc)
            + timedelta(days=refresh_token_expires_days),
            "revoked": False,
        }

        result = await self.sessions.insert_one(session_data)
        session_data["_id"] = result.inserted_id
        session = SessionModel(**session_data)

        # Create refresh token record
        refresh_token_data = {
            "jti": refresh_token_jti,
            "user_id": user_id,
            "session_id": session_id,
            "created_at": datetime.now(timezone.utc),
            "expires_at": datetime.now(timezone.utc)
            + timedelta(days=refresh_token_expires_days),
            "revoked": False,
            "used": False,
        }
        await self.refresh_tokens.insert_one(refresh_token_data)

        return session, refresh_token_jti

    async def get_session_by_id(self, session_id: str) -> Optional[SessionModel]:
        """Get session by session_id"""
        session_doc = await self.sessions.find_one({"session_id": session_id})
        if session_doc:
            return SessionModel(**session_doc)
        return None

    async def get_session_by_refresh_jti(
        self, refresh_jti: str
    ) -> Optional[SessionModel]:
        """Get session by refresh token JTI"""
        session_doc = await self.sessions.find_one({"refresh_token_jti": refresh_jti})
        if session_doc:
            return SessionModel(**session_doc)
        return None

    async def validate_session(self, session_id: str) -> bool:
        """Check if session is valid (not revoked and not expired)"""
        session = await self.get_session_by_id(session_id)
        if not session:
            return False

        if session.revoked:
            return False

        # Ensure timezone-aware comparison
        expires_at = session.expires_at.replace(tzinfo=timezone.utc) if session.expires_at.tzinfo is None else session.expires_at
        if expires_at < datetime.now(timezone.utc):
            return False

        return True

    async def update_session_last_used(self, session_id: str):
        """Update session's last_used timestamp"""
        await self.sessions.update_one(
            {"session_id": session_id}, {"$set": {"last_used": datetime.now(timezone.utc)}}
        )

    async def revoke_session(self, session_id: str) -> bool:
        """Revoke a specific session"""
        result = await self.sessions.update_one(
            {"session_id": session_id},
            {"$set": {"revoked": True, "revoked_at": datetime.now(timezone.utc)}},
        )

        # Also revoke associated refresh tokens
        session = await self.get_session_by_id(session_id)
        if session:
            await self.refresh_tokens.update_many(
                {"session_id": session_id},
                {"$set": {"revoked": True, "revoked_at": datetime.now(timezone.utc)}},
            )

        return result.modified_count > 0

    async def revoke_all_user_sessions(self, user_id: str) -> int:
        """Revoke all sessions for a user"""
        result = await self.sessions.update_many(
            {"user_id": user_id, "revoked": False},
            {"$set": {"revoked": True, "revoked_at": datetime.now(timezone.utc)}},
        )

        # Also revoke all refresh tokens
        await self.refresh_tokens.update_many(
            {"user_id": user_id, "revoked": False},
            {"$set": {"revoked": True, "revoked_at": datetime.now(timezone.utc)}},
        )

        return result.modified_count

    async def list_user_sessions(self, user_id: str) -> List[SessionModel]:
        """List all active sessions for a user"""
        cursor = self.sessions.find(
            {
                "user_id": user_id,
                "revoked": False,
                "expires_at": {"$gt": datetime.now(timezone.utc)},
            }
        ).sort("last_used", -1)

        sessions = []
        async for doc in cursor:
            sessions.append(SessionModel(**doc))

        return sessions

    async def count_active_sessions(self, user_id: str) -> int:
        """Count active sessions for a user"""
        return await self.sessions.count_documents(
            {
                "user_id": user_id,
                "revoked": False,
                "expires_at": {"$gt": datetime.now(timezone.utc)},
            }
        )

    # Refresh token methods

    async def validate_refresh_token(self, jti: str) -> Optional[RefreshTokenModel]:
        """Validate refresh token and return it if valid"""
        token_doc = await self.refresh_tokens.find_one({"jti": jti})
        if not token_doc:
            return None

        token = RefreshTokenModel(**token_doc)

        # Check if revoked
        if token.revoked:
            return None

        # Check if expired - ensure timezone-aware comparison
        expires_at = token.expires_at.replace(tzinfo=timezone.utc) if token.expires_at.tzinfo is None else token.expires_at
        if expires_at < datetime.now(timezone.utc):
            return None

        # Check if already used (for rotation)
        if token.used:
            return None

        return token

    async def mark_refresh_token_used(self, jti: str):
        """Mark refresh token as used (for rotation)"""
        await self.refresh_tokens.update_one(
            {"jti": jti}, {"$set": {"used": True, "used_at": datetime.now(timezone.utc)}}
        )

    async def rotate_refresh_token(
        self,
        old_jti: str,
        session_id: str,
        user_id: str,
        refresh_token_expires_days: int = 7,
    ) -> str:
        """Create new refresh token and mark old one as used"""
        # Mark old token as used
        await self.mark_refresh_token_used(old_jti)

        # Create new refresh token
        new_jti = str(uuid.uuid4())
        refresh_token_data = {
            "jti": new_jti,
            "user_id": user_id,
            "session_id": session_id,
            "parent_jti": old_jti,
            "created_at": datetime.now(timezone.utc),
            "expires_at": datetime.now(timezone.utc)
            + timedelta(days=refresh_token_expires_days),
            "revoked": False,
            "used": False,
        }
        await self.refresh_tokens.insert_one(refresh_token_data)

        # Update session with new refresh token JTI
        await self.sessions.update_one(
            {"session_id": session_id}, {"$set": {"refresh_token_jti": new_jti}}
        )

        return new_jti

    async def revoke_refresh_token(self, jti: str):
        """Revoke a specific refresh token"""
        await self.refresh_tokens.update_one(
            {"jti": jti}, {"$set": {"revoked": True, "revoked_at": datetime.now(timezone.utc)}}
        )
