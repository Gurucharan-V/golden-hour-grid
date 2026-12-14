from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.sms import SMSIncomingRequest, SMSDispatchResponse
from app.services.dispatch_service import DispatchService
from app.services.sms_service import SMSService

router = APIRouter()


@router.post("/incoming", response_model=SMSDispatchResponse)
async def handle_incoming_sms(
    request: SMSIncomingRequest,
    db: AsyncSession = Depends(get_db)
):
    """Handle incoming SMS from gateway"""
    dispatch_service = DispatchService(db)
    sms_service = SMSService(dispatch_service)

    result = await sms_service.handle_incoming_sms(request)
    return result


@router.post("/missed-call")
async def handle_missed_call(
    from_number: str,
    db: AsyncSession = Depends(get_db)
):
    """Handle missed call (webhook from telephony provider)"""
    dispatch_service = DispatchService(db)
    sms_service = SMSService(dispatch_service)

    response = await sms_service.handle_missed_call(from_number)
    return {"message": response}


@router.post("/missed-call-followup", response_model=SMSDispatchResponse)
async def handle_missed_call_followup(
    from_number: str,
    body: str,
    db: AsyncSession = Depends(get_db)
):
    """Handle SMS follow-up after missed call"""
    dispatch_service = DispatchService(db)
    sms_service = SMSService(dispatch_service)

    result = await sms_service.handle_missed_call_followup(from_number, body)
    return result


@router.get("/status")
async def get_sms_status(db: AsyncSession = Depends(get_db)):
    """Get SMS service status"""
    dispatch_service = DispatchService(db)
    sms_service = SMSService(dispatch_service)
    return await sms_service.get_status()