from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime
import uuid


class PlacementRunRequest(BaseModel):
    corridor_id: uuid.UUID
    name: str = "Placement Optimization"
    algorithm: str = "max-coverage"
    ambulances_to_add: int = 0
    first_aid_nodes_to_add: int = 0
    hour_of_day: int = 14
    weather_condition: str = "clear"


class PlacementRunBase(BaseModel):
    corridor_id: uuid.UUID
    name: str
    algorithm: str
    params: dict
    existing_ambulance_base_ids: Optional[List[uuid.UUID]] = []
    existing_first_aid_node_ids: Optional[List[uuid.UUID]] = []
    proposed_ambulance_base_ids: Optional[List[uuid.UUID]] = []
    proposed_first_aid_node_ids: Optional[List[uuid.UUID]] = []
    coverage_before_pct: Optional[float] = None
    coverage_after_pct: Optional[float] = None
    km_covered_before: Optional[float] = None
    km_covered_after: Optional[float] = None
    status: str = "pending"


class PlacementRunResponse(PlacementRunBase):
    id: uuid.UUID
    created_at: datetime
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class PlacementRunListResponse(BaseModel):
    placement_runs: List[PlacementRunResponse]
    total: int