from typing import Any, Generic, TypeVar

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorCollection

T = TypeVar("T")


def serialize_id(doc: dict[str, Any]) -> dict[str, Any]:
    """Convert MongoDB _id ObjectId to string."""
    if doc and "_id" in doc:
        doc["_id"] = str(doc["_id"])
    return doc


class BaseRepository(Generic[T]):
    def __init__(self, collection: AsyncIOMotorCollection) -> None:
        self._collection = collection

    async def find_by_id(self, doc_id: str) -> dict[str, Any] | None:
        try:
            oid = ObjectId(doc_id)
        except Exception:
            return None
        doc = await self._collection.find_one({"_id": oid})
        return serialize_id(doc) if doc else None

    async def find_all(self) -> list[dict[str, Any]]:
        cursor = self._collection.find()
        return [serialize_id(doc) async for doc in cursor]

    async def insert(self, data: dict[str, Any]) -> str:
        result = await self._collection.insert_one(data)
        return str(result.inserted_id)

    async def delete_by_id(self, doc_id: str) -> bool:
        try:
            oid = ObjectId(doc_id)
        except Exception:
            return False
        result = await self._collection.delete_one({"_id": oid})
        return result.deleted_count == 1
