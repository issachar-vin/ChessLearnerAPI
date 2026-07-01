from enum import StrEnum

from pydantic import BaseModel


class Mode(StrEnum):
    guided = "guided"  # opponent follows the selected opening line
    sparring = "sparring"  # opponent plays the most common book move
    challenge = "challenge"  # opponent plays the engine's strongest move


class MoveOption(BaseModel):
    uci: str | None
    san: str | None


class ModePreviews(BaseModel):
    """What each mode would play from the current position."""

    guided: MoveOption
    sparring: MoveOption
    challenge: MoveOption


class AnalyzeRequest(BaseModel):
    fen: str
    moves_played: list[str] = []  # UCI moves played so far
    opening_id: str | None = None


class AnalyzeResponse(BaseModel):
    recommended: MoveOption  # the move to suggest to the learner
    previews: ModePreviews
    legal_moves: list[str]
    on_line: bool  # still following the selected opening line
    in_book: bool  # position exists in the opening book
    eco: str | None = None
    name: str | None = None


class AIMoveRequest(BaseModel):
    fen: str
    moves_played: list[str] = []
    mode: Mode = Mode.sparring
    opening_id: str | None = None  # the learner's training line (guided/previews)
    # Bias: opponent follows this opening's line, then reverts to `mode` once off-line.
    ai_opening_id: str | None = None


class AIMoveResponse(BaseModel):
    move: str | None
    move_san: str | None
    previews: ModePreviews  # alternatives the other modes would have played
    on_line: bool
    in_book: bool
    eco: str | None = None
    name: str | None = None


class ReviewRequest(BaseModel):
    moves: list[str] = []  # UCI moves of the game, in order
    think_ms: int = 100  # engine time per position


class MoveReview(BaseModel):
    ply: int  # 1-based ply of the reviewed move
    uci: str
    san: str | None
    classification: (
        str  # brilliant/great/best/excellent/good/inaccuracy/mistake/blunder
    )
    cpl: int  # centipawns lost vs the engine's best move
    best_uci: str | None
    best_san: str | None


class ReviewResponse(BaseModel):
    engine_available: bool
    moves: list[MoveReview]
    white_accuracy: float | None = None
    black_accuracy: float | None = None
