from sqlalchemy import Column, String, Text, Integer, Numeric, Boolean, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from geoalchemy2 import Geometry
from app.core.database import Base
import uuid


class AmbulanceBase(Base):
    __tablename__ = "ambulance_bases"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    base_type = Column(String(50))
    geometry = Column(Geometry(geometry_type="POINT", srid=4326), nullable=False)
    address = Column(Text)
    phone = Column(String(50))
    ambulances_count = Column(Integer, default=1)
    als_count = Column(Integer, default=0)
    bls_count = Column(Integer, default=1)
    operating_hours = Column(String(100), default="24x7")
    coverage_radius_km = Column(Numeric(6, 2))
    source = Column(String(100))
    is_simulated = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())