from pydantic import BaseModel, ConfigDict, field_validator
from typing import Optional, List
from datetime import datetime
import uuid
from app.schemas.geometry import wkb_to_geojson


class GridCellBase(BaseModel):
    sequence_num: int
    km_start: float
    km_end: float
    drive_time_30min: bool = False
    drive_time_60min: bool = False
    traffic_exposure_aadt: Optional[int] = None
    crash_density_score: Optional[float] = None
    mobile_coverage_quality: Optional[str] = None
    priority_score: Optional[float] = None


class GridCellResponse(GridCellBase):
    id: uuid.UUID
    corridor_id: uuid.UUID
    center_point: dict  # GeoJSON Point
    geometry: dict  # GeoJSON Polygon
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @field_validator("center_point", "geometry", mode="before")
    @classmethod
    def _convert_geometry(cls, v):
        return wkb_to_geojson(v)


class GridCellListResponse(BaseModel):
    grid_cells: List[GridCellResponse]
    total: int


class CoverageStats(BaseModel):
    total_km: float
    covered_30min_km: float
    covered_30min_pct: float
    covered_60min_km: float
    covered_60min_pct: float
    trauma_desert_km: float
    trauma_desert_pct: float
    by_hour: dict  # hour -> coverage stats
    by_weather: dict  # weather -> coverage stats