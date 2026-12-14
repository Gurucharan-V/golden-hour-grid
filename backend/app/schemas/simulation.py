from pydantic import BaseModel, ConfigDict
from typing import Optional, Dict, Any
from datetime import datetime
import uuid


class SimulationRunRequest(BaseModel):
    corridor_id: uuid.UUID
    placement_run_id: Optional[uuid.UUID] = None
    name: str
    num_iterations: int = 10000
    crash_rate_per_km_per_year: float = 0.5
    fatality_rate_without_trauma_care: float = 0.15
    fatality_rate_with_trauma_care: float = 0.05
    response_time_threshold_minutes: int = 60
    assumptions: Dict[str, Any] = {}


class SimulationRunBase(BaseModel):
    corridor_id: uuid.UUID
    placement_run_id: Optional[uuid.UUID] = None
    name: str
    num_iterations: int
    crash_rate_per_km_per_year: float
    fatality_rate_without_trauma_care: float
    fatality_rate_with_trauma_care: float
    response_time_threshold_minutes: int
    assumptions: Dict[str, Any]
    results: Optional[Dict[str, Any]] = None
    status: str = "pending"


class SimulationRunResponse(SimulationRunBase):
    id: uuid.UUID
    created_at: datetime
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class SimulationRunListResponse(BaseModel):
    simulation_runs: list[SimulationRunResponse]
    total: int