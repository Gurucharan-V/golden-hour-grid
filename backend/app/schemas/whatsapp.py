from pydantic import BaseModel, ConfigDict
from typing import Optional, List, Dict, Any


class WhatsAppWebhookRequest(BaseModel):
    object: str
    entry: List[Dict[str, Any]]


class WhatsAppMessageRequest(BaseModel):
    messaging_product: str = "whatsapp"
    to: str
    type: str = "text"
    text: Dict[str, str]


class WhatsAppLocationRequest(BaseModel):
    messaging_product: str = "whatsapp"
    to: str
    type: str = "location"
    location: Dict[str, float]


class WhatsAppInteractiveRequest(BaseModel):
    messaging_product: str = "whatsapp"
    to: str
    type: str = "interactive"
    interactive: Dict[str, Any]


class WhatsAppMessageResponse(BaseModel):
    success: bool
    message_id: Optional[str] = None
    error: Optional[str] = None


class WhatsAppIncomingMessage(BaseModel):
    from_number: str
    message_id: str
    timestamp: str
    type: str
    text: Optional[Dict[str, str]] = None
    location: Optional[Dict[str, float]] = None
    interactive: Optional[Dict[str, Any]] = None