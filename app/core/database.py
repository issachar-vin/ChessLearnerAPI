from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import settings


class DatabaseManager:
    _client: AsyncIOMotorClient | None = None
    _db: AsyncIOMotorDatabase | None = None

    @classmethod
    async def connect(cls) -> None:
        cls._client = AsyncIOMotorClient(settings.mongodb_url)
        cls._db = cls._client[settings.database_name]
        await cls._ensure_indexes()

    @classmethod
    async def disconnect(cls) -> None:
        if cls._client:
            cls._client.close()
            cls._client = None
            cls._db = None

    @classmethod
    def get_db(cls) -> AsyncIOMotorDatabase:
        if cls._db is None:
            raise RuntimeError("Database not connected. Call connect() first.")
        return cls._db

    @classmethod
    async def _ensure_indexes(cls) -> None:
        db = cls.get_db()
        await db.openings.create_index("eco")
        await db.openings.create_index("name")
        await db.openings.create_index([("moves.fen", 1)])
