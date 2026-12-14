from sqlalchemy import Column, String, Numeric, Integer, DateTime, ForeignKey, func, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base
import uuid


class DistrictReportCard(Base):
    __tablename__ = "district_report_cards"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    corridor_id = Column(UUID(as_uuid=True), ForeignKey("corridors.id", ondelete="CASCADE"), nullable=False)
    district_name = Column(String(255), nullable=False)
    state = Column(String(100), default="Tamil Nadu")
    total_corridor_km = Column(Numeric(8, 2))
    trauma_desert_km = Column(Numeric(8, 2))
    trauma_desert_pct = Column(Numeric(5, 2))
    population_exposed = Column(Integer)
    crash_density_weighted = Column(Numeric(10, 4))
    coverage_60min_pct = Column(Numeric(5, 2))
    grade = Column(String(2))
    generated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("corridor_id", "district_name", name="uq_district_report"),
    )