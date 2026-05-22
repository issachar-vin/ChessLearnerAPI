from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import get_opening_service
from app.schemas.opening import (
    CreateOpeningRequest,
    ImportOpeningRequest,
    OpeningListItem,
    OpeningResponse,
)
from app.services.opening_service import OpeningService

router = APIRouter(prefix="/openings", tags=["openings"])


@router.get("", response_model=list[OpeningListItem])
async def list_openings(service: OpeningService = Depends(get_opening_service)):
    return await service.list_openings()


@router.get("/{opening_id}", response_model=OpeningResponse)
async def get_opening(
    opening_id: str,
    service: OpeningService = Depends(get_opening_service),
):
    doc = await service.get_opening(opening_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opening not found")
    return {**doc, "id": doc["_id"]}


@router.post("/import", response_model=dict, status_code=status.HTTP_201_CREATED)
async def import_opening(
    req: ImportOpeningRequest,
    service: OpeningService = Depends(get_opening_service),
):
    """Import an opening from a PGN string."""
    try:
        doc_id = await service.import_opening(req)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    return {"id": doc_id, "message": "Opening imported successfully"}


@router.post("", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_opening(
    req: CreateOpeningRequest,
    service: OpeningService = Depends(get_opening_service),
):
    """Create an opening directly (wraps import with explicit fields)."""
    import_req = ImportOpeningRequest(
        pgn=req.pgn,
        eco=req.eco,
        name=req.name,
        description=req.description,
        user_plays=req.user_plays,
        tags=req.tags,
    )
    try:
        doc_id = await service.import_opening(import_req)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    return {"id": doc_id}


@router.delete("/{opening_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_opening(
    opening_id: str,
    service: OpeningService = Depends(get_opening_service),
):
    deleted = await service.delete_opening(opening_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opening not found")
