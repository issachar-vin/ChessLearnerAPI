from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.repositories.base import BaseRepository, serialize_id


class OpeningRepository(BaseRepository):
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        super().__init__(db.openings)

    async def find_by_eco(self, eco: str) -> dict[str, Any] | None:
        doc = await self._collection.find_one({"eco": eco})
        return serialize_id(doc) if doc else None

    async def find_by_fen(self, fen: str) -> list[dict[str, Any]]:
        """Find all openings that contain a given position (by FEN)."""
        cursor = self._collection.find({"moves.fen": fen})
        return [serialize_id(doc) async for doc in cursor]

    async def find_all_summaries(self) -> list[dict[str, Any]]:
        cursor = self._collection.find(
            {},
            {"eco": 1, "name": 1, "description": 1, "user_plays": 1, "tags": 1, "moves": 1},
        )
        docs = [serialize_id(doc) async for doc in cursor]
        return docs
