from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from geoalchemy2 import Geometry
from app.core.database import Base
import uuid


class FirstAidNode(Base):
    __tablename__ = "first_aid_nodes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    node_type = Column(String(50))
    geometry = Column(Geometry(geometry_type="POINT", srid=4326), nullable=False)
    address = Column(Text)
    phone = Column(String(50))
    has_first_aid_kit = Column(Boolean, default=False)
    has_trained_staff = Column(Boolean, default=False)
    operating_hours = Column(String(100))
    contact_person = Column(String(255))
    source = Column(String(100))
    is_simulated = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())