from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.database import get_db
from app.models.corridor import Corridor
from app.schemas.corridor import CorridorResponse, CorridorListResponse

router = APIRouter()


@router.get("", response_model=CorridorListResponse)
async def list_corridors(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Corridor))
    corridors = result.scalars().all()
    return CorridorListResponse(
        corridors=[CorridorResponse.model_validate(c) for c in corridors],
        total=len(corridors)
    )


@router.get("/{corridor_id}", response_model=CorridorResponse)
async def get_corridor(corridor_id: UUID, db: AsyncSession = Depends(get_db)):
    corridor = await db.get(Corridor, corridor_id)
    if not corridor:
        raise HTTPException(status_code=404, detail="Corridor not found")
    return CorridorResponse.model_validate(corridor)