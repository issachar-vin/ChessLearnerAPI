from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.dependencies import get_catalog
from app.schemas.opening import OpeningListItem, OpeningResponse
from app.services.catalog_service import OpeningCatalogService

router = APIRouter(prefix="/openings", tags=["openings"])


@router.get("", response_model=list[OpeningListItem])
async def list_openings(
    search: str | None = Query(None),
    limit: int = Query(100, ge=1, le=500),
    catalog: OpeningCatalogService = Depends(get_catalog),
):
    return [
        OpeningListItem(id=e.id, eco=e.eco, name=e.name, move_count=len(e.moves))
        for e in catalog.list(search, limit)
    ]


@router.get("/{opening_id}", response_model=OpeningResponse)
async def get_opening(
    opening_id: str,
    catalog: OpeningCatalogService = Depends(get_catalog),
):
    entry = catalog.get(opening_id)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Opening not found"
        )
    return OpeningResponse(
        id=entry.id, eco=entry.eco, name=entry.name, pgn=entry.pgn, moves=entry.moves
    )
