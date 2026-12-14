from pydantic import BaseModel, ConfigDict, field_validator
from typing import Optional, List
from datetime import datetime
import uuid
from app.schemas.geometry import wkb_to_geojson


class ScanLogRequest(BaseModel):
    corridor_id: uuid.UUID
    channel: str
    latitude: float
    longitude: float
    location_accuracy_meters: Optional[int] = None
    location_source: str = "gps"
    language: str = "en"
    caller_phone_hash: Optional[str] = None
    emergency_card_accessed: bool = False


class ScanLogResponse(BaseModel):
    id: uuid.UUID
    corridor_id: uuid.UUID
    channel: str
    scan_timestamp: datetime
    location: Optional[dict] = None
    location_accuracy_meters: Optional[int] = None
    location_source: str
    language: str
    recommended_hospital_id: Optional[uuid.UUID] = None
    recommended_first_aid_node_id: Optional[uuid.UUID] = None
    estimated_ambulance_arrival_minutes: Optional[float] = None
    estimated_hospital_arrival_minutes: Optional[float] = None
    actual_ambulance_arrival_minutes: Optional[float] = None
    actual_hospital_arrival_minutes: Optional[float] = None
    caller_phone_hash: Optional[str] = None
    emergency_card_accessed: bool
    synced_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

    @field_validator("location", mode="before")
    @classmethod
    def _convert_location(cls, v):
        return wkb_to_geojson(v)


class ScanLogListResponse(BaseModel):
    scan_logs: List[ScanLogResponse]
    total: int