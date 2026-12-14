from pydantic import BaseModel, ConfigDict, field_validator
from typing import Optional
from datetime import datetime
import uuid
from app.schemas.geometry import wkb_to_geojson


class HospitalBase(BaseModel):
    name: str
    address: Optional[str] = None
    phone: Optional[str] = None
    trauma_level: Optional[str] = None
    trauma_capable: bool = False
    beds_total: Optional[int] = None
    icu_beds: Optional[int] = None
    operating_theatres: Optional[int] = None
    blood_bank: bool = False
    ct_scan: bool = False
    mri: bool = False
    orthopedic_surgeon_24x7: bool = False
    neurosurgeon_24x7: bool = False
    anesthesiologist_24x7: bool = False
    pmjay_empanelled: bool = False
    source: Optional[str] = None
    is_simulated: bool = False


class HospitalResponse(HospitalBase):
    id: uuid.UUID
    geometry: dict  # GeoJSON Point
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @field_validator("geometry", mode="before")
    @classmethod
    def _convert_geometry(cls, v):
        return wkb_to_geojson(v)


class HospitalListResponse(BaseModel):
    hospitals: list[HospitalResponse]
    total: int