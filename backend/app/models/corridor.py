from sqlalchemy import Column, String, Text, Numeric, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from geoalchemy2 import Geometry
from app.core.database import Base
import uuid


class Corridor(Base):
    __tablename__ = "corridors"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    highway_tag = Column(String(50))
    geometry = Column(Geometry(geometry_type="LINESTRING", srid=4326), nullable=False)
    length_km = Column(Numeric(10, 2))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())