from sqlalchemy import Column, String, DateTime, Integer, func, LargeBinary
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base
import uuid


class EmergencyCard(Base):
    __tablename__ = "emergency_cards"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    card_token = Column(String(64), unique=True, nullable=False)
    encrypted_data = Column(LargeBinary, nullable=False)
    encryption_key_hash = Column(String(64), nullable=False)
    access_count = Column(Integer, default=0)
    last_accessed_at = Column(DateTime(timezone=True))
    expires_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())