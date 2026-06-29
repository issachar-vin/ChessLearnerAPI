from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers import game, openings
from app.services.book_service import BookService
from app.services.catalog_service import OpeningCatalogService
from app.services.chess_engine import ChessEngineService, StockfishService

engine = ChessEngineService()
stockfish = StockfishService()
book = BookService(settings.book_path)
catalog = OpeningCatalogService(settings.openings_dir, engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    book.load()
    catalog.load()
    await stockfish.start()
    yield
    await stockfish.stop()
    book.close()


app = FastAPI(
    title="Chess Learner API",
    description="Learn chess openings against a local book and engine",
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(openings.router, prefix="/api")
app.include_router(game.router, prefix="/api")


@app.get("/health")
async def health():
    return {"status": "ok"}
