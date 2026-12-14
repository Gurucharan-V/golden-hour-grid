from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import Optional

from app.core.database import get_db
from app.models.ambulance_base import AmbulanceBase
from app.schemas.ambulance_base import AmbulanceBaseResponse, AmbulanceBaseListResponse

router = APIRouter()


@router.get("", response_model=AmbulanceBaseListResponse)
async def list_ambulance_bases(
    base_type: Optional[str] = Query(None),
    is_active: bool = Query(True),
    limit: int = Query(100, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(AmbulanceBase).where(AmbulanceBase.is_active == is_active)
    if base_type:
        stmt = stmt.where(AmbulanceBase.base_type == base_type)
    stmt = stmt.limit(limit).offset(offset)

    result = await db.execute(stmt)
    bases = result.scalars().all()

    count_stmt = select(func.count()).select_from(AmbulanceBase).where(AmbulanceBase.is_active == is_active)
    if base_type:
        count_stmt = count_stmt.where(AmbulanceBase.base_type == base_type)
    total = (await db.execute(count_stmt)).scalar() or 0

    return AmbulanceBaseListResponse(
        ambulance_bases=[AmbulanceBaseResponse.model_validate(b) for b in bases],
        total=total
    )


@router.get("/{base_id}", response_model=AmbulanceBaseResponse)
async def get_ambulance_base(base_id: UUID, db: AsyncSession = Depends(get_db)):
    base = await db.get(AmbulanceBase, base_id)
    if not base:
        raise HTTPException(status_code=404, detail="Ambulance base not found")
    return AmbulanceBaseResponse.model_validate(base)