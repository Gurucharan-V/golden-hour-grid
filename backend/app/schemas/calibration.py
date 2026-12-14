from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime
import uuid


class CalibrationPointResponse(BaseModel):
    id: uuid.UUID
    corridor_id: uuid.UUID
    grid_cell_id: Optional[uuid.UUID] = None
    from_type: str
    from_id: uuid.UUID
    to_type: str
    to_id: uuid.UUID
    hour_of_day: int
    weather_condition: str
    estimated_minutes: float
    actual_minutes: float
    sample_count: int
    source: str
    recorded_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CalibrationSummary(BaseModel):
    corridor_id: uuid.UUID
    total_points: int
    avg_error_minutes: float
    max_error_minutes: float
    by_hour: dict
    by_weather: dict
    by_route_type: dict
    flagged_stretches: List[dict]  # stretches with persistent high error