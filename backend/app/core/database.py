import asyncio

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import DB_NAME, MONGO_URL

client = AsyncIOMotorClient(MONGO_URL, serverSelectionTimeoutMS=2000, tz_aware=True)
db = client[DB_NAME]


async def db_state() -> str:
    try:
        await asyncio.wait_for(client.admin.command("ping"), timeout=2)
        return "connected"
    except Exception:
        return "unavailable"
