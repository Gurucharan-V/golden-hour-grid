from sqlalchemy import Column, String, SmallInteger, Numeric, DateTime, ForeignKey, func, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from geoalchemy2 import Geometry
from app.core.database import Base
import uuid


class DriveTimeMatrix(Base):
    __tablename__ = "drive_time_matrix"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    corridor_id = Column(UUID(as_uuid=True), ForeignKey("corridors.id", ondelete="CASCADE"), nullable=False)
    from_type = Column(String(50), nullable=False)
    from_id = Column(UUID(as_uuid=True), nullable=False)
    to_type = Column(String(50), nullable=False)
    to_id = Column(UUID(as_uuid=True), nullable=False)
    hour_of_day = Column(SmallInteger, nullable=False)
    weather_condition = Column(String(20), default="clear")
    drive_time_minutes = Column(Numeric(6, 2), nullable=False)
    distance_km = Column(Numeric(6, 2))
    route_geometry = Column(Geometry(geometry_type="LINESTRING", srid=4326))
    computed_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint(
            "corridor_id", "from_type", "from_id", "to_type", "to_id",
            "hour_of_day", "weather_condition",
            name="uq_drive_time_matrix"
        ),
    )