"""Dependency injection providers for FastAPI routes.

The catalog, book, engine and Stockfish singletons are created in app.main and
imported lazily here to avoid a circular import.
"""

from app.services.catalog_service import OpeningCatalogService
from app.services.game_service import GameService


def get_catalog() -> OpeningCatalogService:
    from app.main import catalog

    return catalog


def get_game_service() -> GameService:
    from app.main import book, catalog, engine, stockfish

    return GameService(catalog, book, engine, stockfish)
