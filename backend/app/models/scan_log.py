from sqlalchemy import Column, String, Integer, Numeric, DateTime, ForeignKey, func, Boolean
from sqlalchemy.dialects.postgresql import UUID
from geoalchemy2 import Geometry
from app.core.database import Base
import uuid


class ScanLog(Base):
    __tablename__ = "scan_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    corridor_id = Column(UUID(as_uuid=True), ForeignKey("corridors.id", ondelete="CASCADE"), nullable=False)
    channel = Column(String(20), nullable=False)
    scan_timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    location = Column(Geometry(geometry_type="POINT", srid=4326))
    location_accuracy_meters = Column(Integer)
    location_source = Column(String(50))
    language = Column(String(10), default="en")
    recommended_hospital_id = Column(UUID(as_uuid=True), ForeignKey("hospitals.id"))
    recommended_first_aid_node_id = Column(UUID(as_uuid=True), ForeignKey("first_aid_nodes.id"))
    estimated_ambulance_arrival_minutes = Column(Numeric(6, 2))
    estimated_hospital_arrival_minutes = Column(Numeric(6, 2))
    actual_ambulance_arrival_minutes = Column(Numeric(6, 2))
    actual_hospital_arrival_minutes = Column(Numeric(6, 2))
    caller_phone_hash = Column(String(64))
    emergency_card_accessed = Column(Boolean, default=False)
    synced_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())