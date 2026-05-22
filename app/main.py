from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import DatabaseManager
from app.routers import game, openings
from app.services.chess_engine import StockfishService

stockfish = StockfishService()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await DatabaseManager.connect()
    await stockfish.start()
    yield
    await stockfish.stop()
    await DatabaseManager.disconnect()


app = FastAPI(
    title="Chess Learner API",
    description="Learn chess openings, counters, and responses",
    version="0.1.0",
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
