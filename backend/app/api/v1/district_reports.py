from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.database import get_db
from app.schemas.district_report import DistrictReportCardListResponse
from app.services.district_report_service import DistrictReportService

router = APIRouter()


@router.post("/{corridor_id}/generate", response_model=DistrictReportCardListResponse)
async def generate_district_reports(
    corridor_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Generate district report cards for corridor"""
    service = DistrictReportService(db)
    reports = await service.generate_report_cards(corridor_id)
    return DistrictReportCardListResponse(district_reports=reports, total=len(reports))


@router.get("/{corridor_id}", response_model=DistrictReportCardListResponse)
async def get_district_reports(
    corridor_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get existing district report cards"""
    service = DistrictReportService(db)
    reports = await service.get_report_cards(corridor_id)
    return DistrictReportCardListResponse(district_reports=reports, total=len(reports))