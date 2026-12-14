from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.database import get_db
from app.schemas.calibration import CalibrationSummary
from app.services.calibration_service import CalibrationService

router = APIRouter()


@router.post("/{corridor_id}/run", response_model=CalibrationSummary)
async def run_calibration(
    corridor_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Run calibration analysis comparing estimated vs actual response times"""
    service = CalibrationService(db)
    result = await service.run_calibration(corridor_id)
    return CalibrationSummary(**result)


@router.get("/{corridor_id}", response_model=CalibrationSummary)
async def get_calibration(
    corridor_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get existing calibration summary"""
    # For prototype, re-run calibration
    return await run_calibration(corridor_id, db)