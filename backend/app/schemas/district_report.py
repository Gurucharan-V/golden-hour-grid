from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime
import uuid


class DistrictReportCardResponse(BaseModel):
    id: uuid.UUID
    corridor_id: uuid.UUID
    district_name: str
    state: str
    total_corridor_km: float
    trauma_desert_km: float
    trauma_desert_pct: float
    population_exposed: int
    crash_density_weighted: float
    coverage_60min_pct: float
    grade: str
    generated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DistrictReportCardListResponse(BaseModel):
    district_reports: List[DistrictReportCardResponse]
    total: int