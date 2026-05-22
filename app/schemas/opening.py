from pydantic import BaseModel

from app.models.opening import MoveEntry


class OpeningResponse(BaseModel):
    id: str
    eco: str
    name: str
    description: str | None
    pgn: str
    user_plays: str
    moves: list[MoveEntry]
    tags: list[str]


class OpeningListItem(BaseModel):
    id: str
    eco: str
    name: str
    description: str | None
    user_plays: str
    tags: list[str]
    move_count: int


class ImportOpeningRequest(BaseModel):
    pgn: str
    eco: str | None = None
    name: str | None = None
    description: str | None = None
    user_plays: str = "white"
    tags: list[str] = []


class CreateOpeningRequest(BaseModel):
    eco: str
    name: str
    description: str | None = None
    pgn: str
    user_plays: str = "white"
    tags: list[str] = []
