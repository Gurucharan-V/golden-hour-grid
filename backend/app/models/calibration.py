from sqlalchemy import Column, String, SmallInteger, Numeric, Integer, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base
import uuid


class CalibrationPoint(Base):
    __tablename__ = "calibration_points"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    corridor_id = Column(UUID(as_uuid=True), ForeignKey("corridors.id", ondelete="CASCADE"), nullable=False)
    grid_cell_id = Column(UUID(as_uuid=True), ForeignKey("grid_cells.id", ondelete="SET NULL"))
    from_type = Column(String(50), nullable=False)
    from_id = Column(UUID(as_uuid=True), nullable=False)
    to_type = Column(String(50), nullable=False)
    to_id = Column(UUID(as_uuid=True), nullable=False)
    hour_of_day = Column(SmallInteger, nullable=False)
    weather_condition = Column(String(20), default="clear")
    estimated_minutes = Column(Numeric(6, 2), nullable=False)
    actual_minutes = Column(Numeric(6, 2), nullable=False)
    sample_count = Column(Integer, default=1)
    source = Column(String(50))
    recorded_at = Column(DateTime(timezone=True), server_default=func.now())