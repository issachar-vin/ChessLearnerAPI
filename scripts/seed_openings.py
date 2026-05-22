"""Seed the database with beginner chess openings (upserts by ECO code)."""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import DatabaseManager
from app.repositories.opening_repository import OpeningRepository
from app.services.chess_engine import ChessEngineService, StockfishService
from app.services.opening_service import OpeningService
from app.schemas.opening import ImportOpeningRequest

# Each PGN is extended to 8+ plies so the book is deep enough to be useful.
# Main lines chosen for clarity and popularity at beginner/intermediate level.
OPENINGS = [
    {
        "eco": "C50",
        "name": "Italian Game",
        "description": (
            "One of the oldest and most classical openings. White develops quickly, "
            "controls the center, and targets the f7 pawn. A great starting point for beginners."
        ),
        "pgn": "1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 4. c3 Nf6 5. d4 exd4 6. cxd4 Bb4+ 7. Bd2 Bxd2+ 8. Nbxd2",
        "user_plays": "white",
        "tags": ["classical", "beginner", "e4"],
    },
    {
        "eco": "C60",
        "name": "Ruy Lopez (Spanish Opening)",
        "description": (
            "One of the most popular openings at all levels. White pressures the knight "
            "defending e5, forcing Black to defend precisely. Leads to rich strategic play."
        ),
        "pgn": "1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 4. Ba4 Nf6 5. O-O Be7 6. Re1 b5 7. Bb3 d6 8. c3 O-O",
        "user_plays": "white",
        "tags": ["classical", "intermediate", "e4"],
    },
    {
        "eco": "C45",
        "name": "Scotch Game",
        "description": (
            "White challenges Black's center immediately with d4, leading to open, tactical play. "
            "Favored by Kasparov. Great for players who like early action."
        ),
        "pgn": "1. e4 e5 2. Nf3 Nc6 3. d4 exd4 4. Nxd4 Nf6 5. Nxc6 bxc6 6. e5 Qe7 7. Qe2 Nd5 8. c4 Ba6",
        "user_plays": "white",
        "tags": ["classical", "beginner", "e4", "open"],
    },
    {
        "eco": "D06",
        "name": "Queen's Gambit Declined",
        "description": (
            "White offers a pawn to gain central control; Black declines and fights for the center "
            "with e6. One of the oldest and most respected openings. Solid and strategic."
        ),
        "pgn": "1. d4 d5 2. c4 e6 3. Nc3 Nf6 4. Bg5 Be7 5. e3 O-O 6. Nf3 h6 7. Bh4 b6 8. Bd3",
        "user_plays": "white",
        "tags": ["classical", "beginner", "d4", "strategic"],
    },
    {
        "eco": "D02",
        "name": "London System",
        "description": (
            "A solid, reliable system for White that can be played against almost any Black setup. "
            "Easy to learn and hard to refute — ideal for beginners who want a consistent plan."
        ),
        "pgn": "1. d4 d5 2. Nf3 Nf6 3. Bf4 e6 4. e3 Bd6 5. Bxd6 Qxd6 6. Nbd2 O-O 7. c3 b6 8. Bd3",
        "user_plays": "white",
        "tags": ["system", "beginner", "d4", "solid"],
    },
    {
        "eco": "B20",
        "name": "Sicilian Defense — Najdorf",
        "description": (
            "The most popular and combative response to 1.e4. Black fights asymmetrically "
            "and aims for queenside counterplay while White attacks on the kingside."
        ),
        "pgn": "1. e4 c5 2. Nf3 d6 3. d4 cxd4 4. Nxd4 Nf6 5. Nc3 a6 6. Be3 e5 7. Nb3 Be6 8. f3 Be7",
        "user_plays": "black",
        "tags": ["dynamic", "intermediate", "e4", "counterplay"],
    },
    {
        "eco": "C00",
        "name": "French Defense",
        "description": (
            "Black builds a solid pawn structure and plans to undermine White's center with c5 or e5. "
            "Leads to strategic battles where Black's plan is clear from the start."
        ),
        "pgn": "1. e4 e6 2. d4 d5 3. Nc3 Nf6 4. Bg5 Be7 5. e5 Nfd7 6. Bxe7 Qxe7 7. f4 a6 8. Nf3 c5",
        "user_plays": "black",
        "tags": ["solid", "beginner", "e4", "strategic"],
    },
    {
        "eco": "B10",
        "name": "Caro-Kann Defense",
        "description": (
            "A solid defense against 1.e4. Black supports d5 with c6 and aims for a sound "
            "pawn structure without the space concessions of the French. Very beginner-friendly."
        ),
        "pgn": "1. e4 c6 2. d4 d5 3. Nc3 dxe4 4. Nxe4 Bf5 5. Ng3 Bg6 6. h4 h6 7. Nf3 Nd7 8. h5 Bh7",
        "user_plays": "black",
        "tags": ["solid", "beginner", "e4", "strategic"],
    },
    {
        "eco": "E60",
        "name": "King's Indian Defense",
        "description": (
            "Black allows White to build a big center then strikes back with e5 or c5. "
            "Leads to sharp, double-edged positions. Favored by Fischer and Kasparov."
        ),
        "pgn": "1. d4 Nf6 2. c4 g6 3. Nc3 Bg7 4. e4 d6 5. Nf3 O-O 6. Be2 e5 7. O-O Nc6 8. d5 Ne7",
        "user_plays": "black",
        "tags": ["dynamic", "intermediate", "d4", "hypermodern"],
    },
    {
        "eco": "A45",
        "name": "King's Indian Attack",
        "description": (
            "White sets up a flexible kingside formation that works against many Black setups. "
            "Useful because you only need to learn one plan regardless of Black's response."
        ),
        "pgn": "1. Nf3 d5 2. g3 Nf6 3. Bg2 e6 4. O-O Be7 5. d3 O-O 6. Nbd2 c5 7. e4 Nc6 8. Re1 b5",
        "user_plays": "white",
        "tags": ["system", "beginner", "flexible", "kingside"],
    },
]


async def upsert_opening(repo: OpeningRepository, service: OpeningService, opening: dict) -> str:
    """Insert or replace an opening by ECO code."""
    existing = await repo.find_by_eco(opening["eco"])
    if existing:
        await repo.delete_by_id(existing["_id"])

    req = ImportOpeningRequest(
        pgn=opening["pgn"],
        eco=opening["eco"],
        name=opening["name"],
        description=opening["description"],
        user_plays=opening["user_plays"],
        tags=opening["tags"],
    )
    return await service.import_opening(req)


async def seed():
    await DatabaseManager.connect()
    db = DatabaseManager.get_db()
    repo = OpeningRepository(db)
    engine = ChessEngineService()
    service = OpeningService(repo, engine, StockfishService())

    updated = 0
    added = 0
    for opening in OPENINGS:
        existing = await repo.find_by_eco(opening["eco"])
        action = "update" if existing else "add"
        doc_id = await upsert_opening(repo, service, opening)
        move_count = len(engine.parse_pgn(opening["pgn"]))
        print(f"  {action:6s} {opening['eco']} {opening['name']} ({move_count} plies) → {doc_id}")
        if action == "update":
            updated += 1
        else:
            added += 1

    await DatabaseManager.disconnect()
    print(f"\nDone — {added} added, {updated} updated.")


if __name__ == "__main__":
    asyncio.run(seed())
