from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime
import uuid


class CorridorBase(BaseModel):
    name: str
    description: Optional[str] = None
    highway_tag: Optional[str] = None
    length_km: Optional[float] = None


class CorridorCreate(CorridorBase):
    pass


class CorridorResponse(CorridorBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CorridorListResponse(BaseModel):
    corridors: list[CorridorResponse]
    total: int