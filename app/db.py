import os

from motor.motor_asyncio import AsyncIOMotorClient

MONGO_URL = os.getenv("MONGO_URL", "mongodb://root:example@localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "auth_db")

client = AsyncIOMotorClient(MONGO_URL)
db = client[DATABASE_NAME]
