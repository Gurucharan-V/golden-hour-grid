from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.database import get_db
from app.schemas.dispatch import DispatchRequest, DispatchResponse
from app.services.dispatch_service import DispatchService

router = APIRouter()


@router.post("", response_model=DispatchResponse)
async def dispatch_emergency(
    request: DispatchRequest,
    db: AsyncSession = Depends(get_db)
):
    """Main emergency dispatch endpoint - used by QR page, WhatsApp, SMS, etc."""
    service = DispatchService(db)
    try:
        response = await service.dispatch(
            corridor_id=request.corridor_id,
            latitude=request.latitude,
            longitude=request.longitude,
            language=request.language,
            location_accuracy_meters=request.location_accuracy_meters,
            location_source=request.location_source,
            channel=request.channel,
            caller_phone_hash=request.caller_phone_hash
        )
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Dispatch failed: {str(e)}")