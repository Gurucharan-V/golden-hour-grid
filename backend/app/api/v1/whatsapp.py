from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.whatsapp import WhatsAppWebhookRequest, WhatsAppMessageResponse
from app.services.dispatch_service import DispatchService
from app.services.whatsapp_service import WhatsAppService
from app.core.config import settings

router = APIRouter()


@router.post("/webhook", response_model=WhatsAppMessageResponse)
async def whatsapp_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Handle incoming WhatsApp webhook from Meta"""
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    # Verify webhook (in production, verify signature)
    # For prototype, we accept all

    dispatch_service = DispatchService(db)
    whatsapp_service = WhatsAppService(dispatch_service)

    result = await whatsapp_service.handle_webhook(payload)
    return result


@router.get("/webhook")
async def whatsapp_webhook_verify(
    hub_mode: str = None,
    hub_challenge: str = None,
    hub_verify_token: str = None
):
    """Webhook verification endpoint for Meta"""
    if hub_verify_token == settings.WHATSAPP_VERIFY_TOKEN:
        return int(hub_challenge) if hub_challenge else "OK"
    raise HTTPException(status_code=403, detail="Invalid verify token")


@router.post("/simulate")
async def simulate_whatsapp_chat(
    messages: list[dict],
    db: AsyncSession = Depends(get_db)
):
    """Simulate a WhatsApp chat for demo purposes"""
    dispatch_service = DispatchService(db)
    whatsapp_service = WhatsAppService(dispatch_service)

    responses = await whatsapp_service.simulate_chat(messages)
    return {"responses": responses}