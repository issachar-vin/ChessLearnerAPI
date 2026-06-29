from pydantic import BaseModel


class MoveEntry(BaseModel):
    """A single move in an opening line."""

    ply: int  # half-move number (1-indexed)
    san: str  # Standard Algebraic Notation, e.g. "e4"
    uci: str  # UCI format, e.g. "e2e4"
    fen: str  # FEN of the position AFTER this move


class CatalogEntry(BaseModel):
    """A named opening line loaded from the reference catalog."""

    id: str
    eco: str  # ECO code, e.g. "C50"
    name: str  # e.g. "Italian Game"
    pgn: str  # PGN of the line
    moves: list[MoveEntry]
