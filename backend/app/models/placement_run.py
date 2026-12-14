from sqlalchemy import Column, String, Numeric, DateTime, ForeignKey, func, JSON
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from app.core.database import Base
import uuid


class PlacementRun(Base):
    __tablename__ = "placement_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    corridor_id = Column(UUID(as_uuid=True), ForeignKey("corridors.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    algorithm = Column(String(50))
    params = Column(JSON)
    existing_ambulance_base_ids = Column(ARRAY(UUID(as_uuid=True)))
    existing_first_aid_node_ids = Column(ARRAY(UUID(as_uuid=True)))
    proposed_ambulance_base_ids = Column(ARRAY(UUID(as_uuid=True)))
    proposed_first_aid_node_ids = Column(ARRAY(UUID(as_uuid=True)))
    coverage_before_pct = Column(Numeric(5, 2))
    coverage_after_pct = Column(Numeric(5, 2))
    km_covered_before = Column(Numeric(8, 2))
    km_covered_after = Column(Numeric(8, 2))
    status = Column(String(20), default="pending")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True))