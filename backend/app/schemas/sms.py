from pydantic import BaseModel, ConfigDict
from typing import Optional


class SMSRequest(BaseModel):
    to: str
    body: str
    from_number: Optional[str] = None


class SMSIncomingRequest(BaseModel):
    from_number: str
    body: str
    timestamp: Optional[str] = None


class SMSResponse(BaseModel):
    success: bool
    message_id: Optional[str] = None
    error: Optional[str] = None


class SMSDispatchResponse(BaseModel):
    to: str
    body: str
    hospital_name: str
    hospital_phone: str
    hospital_distance_km: float
    hospital_drive_time_minutes: float
    first_aid_node_name: str
    first_aid_node_phone: str
    first_aid_node_distance_km: float
    first_aid_node_drive_time_minutes: float
    emergency_numbers: dict
    first_aid_steps: list[str]