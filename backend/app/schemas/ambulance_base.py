from pydantic import BaseModel, ConfigDict, field_validator
from typing import Optional
from datetime import datetime
import uuid
from app.schemas.geometry import wkb_to_geojson


class AmbulanceBaseBase(BaseModel):
    name: str
    base_type: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    ambulances_count: int = 1
    als_count: int = 0
    bls_count: int = 1
    operating_hours: str = "24x7"
    coverage_radius_km: Optional[float] = None
    source: Optional[str] = None
    is_simulated: bool = False
    is_active: bool = True


class AmbulanceBaseResponse(AmbulanceBaseBase):
    id: uuid.UUID
    geometry: dict  # GeoJSON Point
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @field_validator("geometry", mode="before")
    @classmethod
    def _convert_geometry(cls, v):
        return wkb_to_geojson(v)


class AmbulanceBaseListResponse(BaseModel):
    ambulance_bases: list[AmbulanceBaseResponse]
    total: int