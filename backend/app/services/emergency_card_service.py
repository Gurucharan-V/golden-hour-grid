"""
Emergency Card Service - encrypted emergency medical info, released on scan
"""

import structlog
import hashlib
import json
import secrets
from typing import Optional, Dict
from uuid import UUID
from datetime import datetime, timedelta
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.emergency_card import EmergencyCard
from app.schemas.emergency_card import EmergencyCardCreate, EmergencyCardAccess
from app.core.config import settings

logger = structlog.get_logger()


class EmergencyCardService:
    def __init__(self, db: AsyncSession):
        self.db = db

    def _derive_key(self, user_key: str) -> bytes:
        """Derive 32-byte AES key from user-provided key using SHA-256"""
        return hashlib.sha256(user_key.encode()).digest()

    def _hash_key(self, user_key: str) -> str:
        """Hash key for storage"""
        return hashlib.sha256(user_key.encode()).hexdigest()

    def _generate_token(self) -> str:
        """Generate random token for QR URL"""
        return secrets.token_urlsafe(32)

    async def create_card(self, data: EmergencyCardCreate) -> Dict:
        """Create encrypted emergency card"""
        user_key = data.encryption_key
        key = self._derive_key(user_key)
        key_hash = self._hash_key(user_key)
        token = self._generate_token()

        # Prepare plaintext data
        plaintext = json.dumps({
            "blood_group": data.blood_group,
            "allergies": data.allergies,
            "emergency_contact_name": data.emergency_contact_name,
            "emergency_contact_phone": data.emergency_contact_phone,
            "medical_conditions": data.medical_conditions,
            "medications": data.medications
        }).encode()

        # Encrypt with AES-GCM
        aesgcm = AESGCM(key)
        nonce = secrets.token_bytes(12)
        ciphertext = aesgcm.encrypt(nonce, plaintext, None)

        # Store: nonce (12 bytes) + ciphertext
        encrypted_data = nonce + ciphertext

        # Create record
        card = EmergencyCard(
            card_token=token,
            encrypted_data=encrypted_data,
            encryption_key_hash=key_hash,
            expires_at=datetime.utcnow() + timedelta(days=365)
        )
        self.db.add(card)
        await self.db.commit()
        await self.db.refresh(card)

        return {
            "card_token": token,
            "qr_url": f"/emergency-card/{token}",
            "message": "Emergency card created. Save the token securely - it cannot be recovered."
        }

    async def access_card(self, access: EmergencyCardAccess) -> Optional[Dict]:
        """Decrypt and return emergency card data"""
        stmt = select(EmergencyCard).where(EmergencyCard.card_token == access.card_token)
        result = await self.db.execute(stmt)
        card = result.scalar_one_or_none()

        if not card:
            return None

        # Verify key
        provided_key_hash = self._hash_key(access.encryption_key)
        if provided_key_hash != card.encryption_key_hash:
            logger.warning("emergency_card_key_mismatch", token=access.card_token)
            return None

        # Decrypt
        key = self._derive_key(access.encryption_key)
        nonce = card.encrypted_data[:12]
        ciphertext = card.encrypted_data[12:]

        try:
            aesgcm = AESGCM(key)
            plaintext = aesgcm.decrypt(nonce, ciphertext, None)
            data = json.loads(plaintext.decode())
        except Exception as e:
            logger.error("emergency_card_decrypt_failed", error=str(e))
            return None

        # Update access count
        card.access_count += 1
        card.last_accessed_at = datetime.utcnow()
        await self.db.commit()

        return data