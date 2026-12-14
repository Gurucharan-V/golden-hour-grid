from pydantic import BaseModel, ConfigDict, field_validator
from typing import Optional
from datetime import datetime
import uuid
from app.schemas.geometry import wkb_to_geojson


class FirstAidNodeBase(BaseModel):
    name: str
    node_type: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    has_first_aid_kit: bool = False
    has_trained_staff: bool = False
    operating_hours: Optional[str] = None
    contact_person: Optional[str] = None
    source: Optional[str] = None
    is_simulated: bool = False
    is_active: bool = True


class FirstAidNodeResponse(FirstAidNodeBase):
    id: uuid.UUID
    geometry: dict  # GeoJSON Point
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @field_validator("geometry", mode="before")
    @classmethod
    def _convert_geometry(cls, v):
        return wkb_to_geojson(v)


class FirstAidNodeListResponse(BaseModel):
    first_aid_nodes: list[FirstAidNodeResponse]
    total: int