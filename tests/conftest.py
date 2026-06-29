import pytest

from app.core.config import settings
from app.services.book_service import BookService
from app.services.catalog_service import OpeningCatalogService
from app.services.chess_engine import ChessEngineService, StockfishService
from app.services.game_service import GameService


@pytest.fixture(scope="session")
def engine() -> ChessEngineService:
    return ChessEngineService()


@pytest.fixture(scope="session")
def book() -> BookService:
    svc = BookService(settings.book_path)
    svc.load()
    yield svc
    svc.close()


@pytest.fixture(scope="session")
def catalog(engine: ChessEngineService) -> OpeningCatalogService:
    svc = OpeningCatalogService(settings.openings_dir, engine)
    svc.load()
    return svc


@pytest.fixture(scope="session")
def game_service(
    catalog: OpeningCatalogService, book: BookService, engine: ChessEngineService
) -> GameService:
    # No Stockfish binary in tests — challenge previews resolve to None and the
    # engine fallback takes over, which is exactly the off-engine behaviour.
    return GameService(catalog, book, engine, StockfishService())
