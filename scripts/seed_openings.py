"""Seed the database with beginner chess openings."""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import DatabaseManager
from app.repositories.opening_repository import OpeningRepository
from app.services.chess_engine import ChessEngineService
from app.services.opening_service import OpeningService
from app.schemas.opening import ImportOpeningRequest

OPENINGS = [
    {
        "eco": "C50",
        "name": "Italian Game",
        "description": "One of the oldest and most classical openings. White develops quickly toward the center and aims for control of e5.",
        "pgn": "1. e4 e5 2. Nf3 Nc6 3. Bc4",
        "user_plays": "white",
        "tags": ["classical", "beginner", "e4"],
    },
    {
        "eco": "C60",
        "name": "Ruy Lopez (Spanish Opening)",
        "description": "The Ruy Lopez is one of the most popular and successful openings. White pressures the knight defending e5 immediately.",
        "pgn": "1. e4 e5 2. Nf3 Nc6 3. Bb5",
        "user_plays": "white",
        "tags": ["classical", "intermediate", "e4"],
    },
    {
        "eco": "C45",
        "name": "Scotch Game",
        "description": "White challenges Black's center immediately with d4, leading to open, tactical play.",
        "pgn": "1. e4 e5 2. Nf3 Nc6 3. d4 exd4 4. Nxd4",
        "user_plays": "white",
        "tags": ["classical", "beginner", "e4", "open"],
    },
    {
        "eco": "D06",
        "name": "Queen's Gambit",
        "description": "White offers a pawn to gain central control. One of the oldest and most respected openings at all levels.",
        "pgn": "1. d4 d5 2. c4",
        "user_plays": "white",
        "tags": ["classical", "beginner", "d4", "strategic"],
    },
    {
        "eco": "D02",
        "name": "London System",
        "description": "A solid, reliable system for White. Easy to learn and hard to refute — great for beginners.",
        "pgn": "1. d4 d5 2. Nf3 Nf6 3. Bf4",
        "user_plays": "white",
        "tags": ["system", "beginner", "d4", "solid"],
    },
    {
        "eco": "B20",
        "name": "Sicilian Defense",
        "description": "The most popular response to 1.e4. Black fights for the center asymmetrically and aims for counterplay.",
        "pgn": "1. e4 c5",
        "user_plays": "black",
        "tags": ["dynamic", "intermediate", "e4", "counterplay"],
    },
    {
        "eco": "C00",
        "name": "French Defense",
        "description": "Black builds a solid pawn structure and counters in the center. Leads to strategic, positional battles.",
        "pgn": "1. e4 e6 2. d4 d5",
        "user_plays": "black",
        "tags": ["solid", "beginner", "e4", "strategic"],
    },
    {
        "eco": "B10",
        "name": "Caro-Kann Defense",
        "description": "A solid defense against 1.e4. Black supports d5 with c6 and aims for a sound pawn structure.",
        "pgn": "1. e4 c6 2. d4 d5",
        "user_plays": "black",
        "tags": ["solid", "beginner", "e4", "strategic"],
    },
    {
        "eco": "E60",
        "name": "King's Indian Defense",
        "description": "Black allows White to build a big center then strikes back with f5 and e5. Leads to sharp, tactical play.",
        "pgn": "1. d4 Nf6 2. c4 g6 3. Nc3 Bg7 4. e4 d6 5. Nf3 O-O",
        "user_plays": "black",
        "tags": ["dynamic", "intermediate", "d4", "hypermodern"],
    },
    {
        "eco": "A45",
        "name": "King's Indian Attack",
        "description": "White sets up a flexible kingside formation that can be played against many Black setups.",
        "pgn": "1. Nf3 d5 2. g3 Nf6 3. Bg2 e6 4. O-O Be7 5. d3",
        "user_plays": "white",
        "tags": ["system", "beginner", "flexible", "kingside"],
    },
]


async def seed():
    await DatabaseManager.connect()
    db = DatabaseManager.get_db()
    repo = OpeningRepository(db)
    engine = ChessEngineService()
    service = OpeningService(repo, engine)

    existing = await repo.find_all()
    existing_ecos = {doc["eco"] for doc in existing}

    seeded = 0
    skipped = 0
    for opening in OPENINGS:
        if opening["eco"] in existing_ecos:
            print(f"  skip  {opening['eco']} {opening['name']}")
            skipped += 1
            continue

        req = ImportOpeningRequest(
            pgn=opening["pgn"],
            eco=opening["eco"],
            name=opening["name"],
            description=opening["description"],
            user_plays=opening["user_plays"],
            tags=opening["tags"],
        )
        doc_id = await service.import_opening(req)
        print(f"  added {opening['eco']} {opening['name']} → {doc_id}")
        seeded += 1

    await DatabaseManager.disconnect()
    print(f"\nDone — {seeded} added, {skipped} skipped.")


if __name__ == "__main__":
    asyncio.run(seed())
