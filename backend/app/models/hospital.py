from sqlalchemy import Column, String, Text, Integer, Boolean, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from geoalchemy2 import Geometry
from app.core.database import Base
import uuid


class Hospital(Base):
    __tablename__ = "hospitals"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    address = Column(Text)
    geometry = Column(Geometry(geometry_type="POINT", srid=4326), nullable=False)
    phone = Column(String(50))
    trauma_level = Column(String(50))
    trauma_capable = Column(Boolean, default=False)
    beds_total = Column(Integer)
    icu_beds = Column(Integer)
    operating_theatres = Column(Integer)
    blood_bank = Column(Boolean, default=False)
    ct_scan = Column(Boolean, default=False)
    mri = Column(Boolean, default=False)
    orthopedic_surgeon_24x7 = Column(Boolean, default=False)
    neurosurgeon_24x7 = Column(Boolean, default=False)
    anesthesiologist_24x7 = Column(Boolean, default=False)
    pmjay_empanelled = Column(Boolean, default=False)
    source = Column(String(100))
    is_simulated = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())