from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import get_opening_service
from app.schemas.game import (
    AIMoveRequest,
    AIMoveResponse,
    AnalyzeRequest,
    AnalyzeResponse,
)
from app.services.opening_service import OpeningService

router = APIRouter(prefix="/game", tags=["game"])


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_position(
    req: AnalyzeRequest,
    service: OpeningService = Depends(get_opening_service),
):
    """
    Analyze the current board position for a given opening.
    Returns the optimal next move, expected counter-move, and legal moves.
    Called when the player picks up or hovers a piece.
    """
    try:
        return await service.analyze_position(
            opening_id=req.opening_id,
            fen=req.fen,
            moves_played=req.moves_played,
            countering_enabled=req.countering_enabled,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


@router.post("/ai-move", response_model=AIMoveResponse)
async def get_ai_move(
    req: AIMoveRequest,
    service: OpeningService = Depends(get_opening_service),
):
    """
    Get the AI's move for the current position.
    Called after the player completes their move.
    """
    try:
        return await service.get_ai_move(
            opening_id=req.opening_id,
            fen=req.fen,
            moves_played=req.moves_played,
            countering_enabled=req.countering_enabled,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
