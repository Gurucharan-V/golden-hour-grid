from sqlalchemy import Column, String, Integer, Numeric, Boolean, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from geoalchemy2 import Geometry
from app.core.database import Base
import uuid


class GridCell(Base):
    __tablename__ = "grid_cells"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    corridor_id = Column(UUID(as_uuid=True), ForeignKey("corridors.id", ondelete="CASCADE"), nullable=False)
    sequence_num = Column(Integer, nullable=False)
    geometry = Column(Geometry(geometry_type="POLYGON", srid=4326), nullable=False)
    center_point = Column(Geometry(geometry_type="POINT", srid=4326), nullable=False)
    km_start = Column(Numeric(10, 2), nullable=False)
    km_end = Column(Numeric(10, 2), nullable=False)
    drive_time_30min = Column(Boolean, default=False)
    drive_time_60min = Column(Boolean, default=False)
    traffic_exposure_aadt = Column(Integer)
    crash_density_score = Column(Numeric(10, 4))
    mobile_coverage_quality = Column(String(20))  # 'good', 'poor', 'dead_zone'
    priority_score = Column(Numeric(10, 4))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())