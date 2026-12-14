from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.database import get_db
from app.schemas.emergency_card import EmergencyCardCreate, EmergencyCardAccess, EmergencyCardResponse
from app.services.emergency_card_service import EmergencyCardService

router = APIRouter()


@router.post("/create", response_model=EmergencyCardResponse)
async def create_emergency_card(
    request: EmergencyCardCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create encrypted emergency card"""
    service = EmergencyCardService(db)
    result = await service.create_card(request)
    return EmergencyCardResponse(
        id=UUID(result["card_token"][:32].ljust(32, "0")),  # placeholder
        card_token=result["card_token"],
        access_count=0,
        created_at=None
    )


@router.post("/access")
async def access_emergency_card(
    request: EmergencyCardAccess,
    db: AsyncSession = Depends(get_db)
):
    """Access emergency card data (requires token and encryption key)"""
    service = EmergencyCardService(db)
    data = await service.access_card(request)
    if data is None:
        raise HTTPException(status_code=403, detail="Invalid token or encryption key")
    return data