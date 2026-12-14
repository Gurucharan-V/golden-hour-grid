from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import Optional

from app.core.database import get_db
from app.models.hospital import Hospital
from app.schemas.hospital import HospitalResponse, HospitalListResponse

router = APIRouter()


@router.get("", response_model=HospitalListResponse)
async def list_hospitals(
    trauma_capable: Optional[bool] = Query(None),
    limit: int = Query(100, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Hospital)
    if trauma_capable is not None:
        stmt = stmt.where(Hospital.trauma_capable == trauma_capable)
    stmt = stmt.limit(limit).offset(offset)

    result = await db.execute(stmt)
    hospitals = result.scalars().all()

    # Count total
    count_stmt = select(func.count()).select_from(Hospital)
    if trauma_capable is not None:
        count_stmt = count_stmt.where(Hospital.trauma_capable == trauma_capable)
    total = (await db.execute(count_stmt)).scalar() or 0

    return HospitalListResponse(
        hospitals=[HospitalResponse.model_validate(h) for h in hospitals],
        total=total
    )


@router.get("/{hospital_id}", response_model=HospitalResponse)
async def get_hospital(hospital_id: UUID, db: AsyncSession = Depends(get_db)):
    hospital = await db.get(Hospital, hospital_id)
    if not hospital:
        raise HTTPException(status_code=404, detail="Hospital not found")
    return HospitalResponse.model_validate(hospital)