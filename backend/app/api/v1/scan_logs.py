from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import Optional

from app.core.database import get_db
from app.models.scan_log import ScanLog
from app.schemas.scan_log import ScanLogRequest, ScanLogResponse, ScanLogListResponse

router = APIRouter()


@router.post("", response_model=ScanLogResponse)
async def create_scan_log(
    request: ScanLogRequest,
    db: AsyncSession = Depends(get_db)
):
    """Log a scan from any channel (used by QR page after dispatch)"""
    log = ScanLog(
        corridor_id=request.corridor_id,
        channel=request.channel,
        location=func.ST_SetSRID(func.ST_MakePoint(request.longitude, request.latitude), 4326),
        location_accuracy_meters=request.location_accuracy_meters,
        location_source=request.location_source,
        language=request.language,
        caller_phone_hash=request.caller_phone_hash,
        emergency_card_accessed=request.emergency_card_accessed
    )
    db.add(log)
    await db.commit()
    await db.refresh(log)
    return ScanLogResponse.model_validate(log)


@router.get("", response_model=ScanLogListResponse)
async def list_scan_logs(
    corridor_id: Optional[UUID] = None,
    channel: Optional[str] = None,
    limit: int = Query(100, le=1000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(ScanLog).order_by(ScanLog.scan_timestamp.desc())
    if corridor_id:
        stmt = stmt.where(ScanLog.corridor_id == corridor_id)
    if channel:
        stmt = stmt.where(ScanLog.channel == channel)
    stmt = stmt.limit(limit).offset(offset)

    result = await db.execute(stmt)
    logs = result.scalars().all()

    count_stmt = select(func.count()).select_from(ScanLog)
    if corridor_id:
        count_stmt = count_stmt.where(ScanLog.corridor_id == corridor_id)
    if channel:
        count_stmt = count_stmt.where(ScanLog.channel == channel)
    total = (await db.execute(count_stmt)).scalar() or 0

    return ScanLogListResponse(
        scan_logs=[ScanLogResponse.model_validate(l) for l in logs],
        total=total
    )