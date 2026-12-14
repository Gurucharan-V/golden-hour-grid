from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime
import uuid


class HospitalRecommendation(BaseModel):
    hospital_id: uuid.UUID
    name: str
    address: Optional[str] = None
    phone: Optional[str] = None
    trauma_level: Optional[str] = None
    trauma_capable: bool
    drive_time_minutes: float
    distance_km: float
    geometry: dict
    has_blood_bank: bool
    has_ct_scan: bool
    has_orthopedic_24x7: bool
    has_neurosurgeon_24x7: bool
    has_anesthesiologist_24x7: bool
    pre_alert_sent: bool = False


class FirstAidNodeRecommendation(BaseModel):
    node_id: uuid.UUID
    name: str
    node_type: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    drive_time_minutes: float
    distance_km: float
    geometry: dict
    has_first_aid_kit: bool
    has_trained_staff: bool
    operating_hours: Optional[str] = None


class DispatchRequest(BaseModel):
    corridor_id: uuid.UUID
    latitude: float
    longitude: float
    language: str = "en"
    location_accuracy_meters: Optional[int] = None
    location_source: str = "gps"
    channel: str = "qr"
    caller_phone_hash: Optional[str] = None


class DispatchResponse(BaseModel):
    scan_id: uuid.UUID
    timestamp: datetime
    location: dict  # GeoJSON Point
    recommended_hospital: HospitalRecommendation
    recommended_first_aid_node: FirstAidNodeRecommendation
    estimated_ambulance_arrival_minutes: float
    estimated_hospital_arrival_minutes: float
    emergency_numbers: dict  # {"108": "108", "112": "112"}
    first_aid_steps: List[str]
    good_samaritan_note: str
    cashless_scheme_note: str
    offline_mode: bool = False