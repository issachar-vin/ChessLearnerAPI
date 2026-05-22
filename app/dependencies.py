"""Dependency injection providers for FastAPI routes."""

from fastapi import Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import DatabaseManager
from app.repositories.opening_repository import OpeningRepository
from app.services.chess_engine import ChessEngineService
from app.services.opening_service import OpeningService


def get_db() -> AsyncIOMotorDatabase:
    return DatabaseManager.get_db()


def get_opening_repo(db: AsyncIOMotorDatabase = Depends(get_db)) -> OpeningRepository:
    return OpeningRepository(db)


def get_chess_engine() -> ChessEngineService:
    return ChessEngineService()


def get_opening_service(
    repo: OpeningRepository = Depends(get_opening_repo),
    engine: ChessEngineService = Depends(get_chess_engine),
) -> OpeningService:
    return OpeningService(repo, engine)
