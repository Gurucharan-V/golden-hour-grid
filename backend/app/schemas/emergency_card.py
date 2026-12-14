from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime
import uuid


class EmergencyCardCreate(BaseModel):
    blood_group: Optional[str] = None
    allergies: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    medical_conditions: Optional[str] = None
    medications: Optional[str] = None
    encryption_key: str  # User-provided key for encryption


class EmergencyCardAccess(BaseModel):
    card_token: str
    encryption_key: str


class EmergencyCardResponse(BaseModel):
    id: uuid.UUID
    card_token: str
    access_count: int
    last_accessed_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)