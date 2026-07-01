from fastapi import APIRouter, Depends

from app.dependencies import get_game_service
from app.schemas.game import (
    AIMoveRequest,
    AIMoveResponse,
    AnalyzeRequest,
    AnalyzeResponse,
    ReviewRequest,
    ReviewResponse,
)
from app.services.game_service import GameService

router = APIRouter(prefix="/game", tags=["game"])


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_position(
    req: AnalyzeRequest,
    service: GameService = Depends(get_game_service),
):
    """Recommended learner move, per-mode previews, and the live opening name."""
    return await service.analyze(req.fen, req.moves_played, req.opening_id)


@router.post("/ai-move", response_model=AIMoveResponse)
async def get_ai_move(
    req: AIMoveRequest,
    service: GameService = Depends(get_game_service),
):
    """The opponent's move for the selected mode, plus what the other modes would play."""
    return await service.ai_move(
        req.fen, req.moves_played, req.mode, req.opening_id, req.ai_opening_id
    )


@router.post("/review", response_model=ReviewResponse)
async def review_game(
    req: ReviewRequest,
    service: GameService = Depends(get_game_service),
):
    """Stockfish review of a finished game: per-move classification and accuracy."""
    return await service.review(req.moves, req.think_ms)
