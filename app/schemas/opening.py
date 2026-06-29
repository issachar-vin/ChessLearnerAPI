from pydantic import BaseModel

from app.models.opening import MoveEntry


class OpeningListItem(BaseModel):
    id: str
    eco: str
    name: str
    move_count: int


class OpeningResponse(BaseModel):
    id: str
    eco: str
    name: str
    pgn: str
    moves: list[MoveEntry]
