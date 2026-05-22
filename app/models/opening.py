from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


class MoveEntry(BaseModel):
    """A single move in an opening sequence."""

    ply: int  # half-move number (1-indexed)
    san: str  # Standard Algebraic Notation, e.g. "e4"
    uci: str  # UCI format, e.g. "e2e4"
    fen: str  # FEN of the position AFTER this move
    comment: str | None = None
    is_main_line: bool = True


class Opening(BaseModel):
    """Chess opening stored as an ordered sequence of moves."""

    id: str | None = Field(None, alias="_id")
    eco: str  # ECO code, e.g. "C50"
    name: str  # e.g. "Italian Game"
    description: str | None = None
    pgn: str  # Full PGN string of the main line
    user_plays: str = "white"  # which color the learner plays
    moves: list[MoveEntry] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    model_config = {"populate_by_name": True}

    def to_doc(self) -> dict[str, Any]:
        data = self.model_dump(exclude={"id"}, by_alias=False)
        return data
