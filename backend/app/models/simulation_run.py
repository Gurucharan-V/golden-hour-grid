from sqlalchemy import Column, String, Integer, Numeric, DateTime, ForeignKey, func, JSON
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base
import uuid


class SimulationRun(Base):
    __tablename__ = "simulation_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    corridor_id = Column(UUID(as_uuid=True), ForeignKey("corridors.id", ondelete="CASCADE"), nullable=False)
    placement_run_id = Column(UUID(as_uuid=True), ForeignKey("placement_runs.id", ondelete="SET NULL"))
    name = Column(String(255), nullable=False)
    num_iterations = Column(Integer, nullable=False)
    crash_rate_per_km_per_year = Column(Numeric(10, 4))
    fatality_rate_without_trauma_care = Column(Numeric(5, 4))
    fatality_rate_with_trauma_care = Column(Numeric(5, 4))
    response_time_threshold_minutes = Column(Integer, default=60)
    assumptions = Column(JSON)
    results = Column(JSON)
    status = Column(String(20), default="pending")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True))