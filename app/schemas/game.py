from pydantic import BaseModel


class AnalyzeRequest(BaseModel):
    opening_id: str
    fen: str
    moves_played: list[str] = []  # UCI moves played so far
    countering_enabled: bool = True


class AnalyzeResponse(BaseModel):
    is_in_opening: bool
    optimal_move: str | None  # UCI — the theory move for the current side
    optimal_move_san: str | None
    counter_move: str | None  # UCI — opponent's expected response
    counter_move_san: str | None
    legal_moves: list[str]  # all legal UCI moves from this position
    opening_move_index: int  # how many moves into the opening we are
    message: str | None = None  # e.g. "Off book — no hint available"


class AIMoveRequest(BaseModel):
    opening_id: str
    fen: str
    moves_played: list[str] = []
    countering_enabled: bool = True


class AIMoveResponse(BaseModel):
    move: str | None  # UCI
    move_san: str | None
    is_in_opening: bool
