import hashlib
from cryptography.fernet import Fernet
from django.conf import settings
from .models import EncryptedIdentityRecord, TokenMapping
from apps.core.privacy import generate_fubt
import logging

logger = logging.getLogger(__name__)


class EncryptionService:
    """Envelope encryption for PII fields."""
    _cipher = None

    @classmethod
    def get_cipher(cls):
        if cls._cipher is None:
            cls._cipher = Fernet(settings.VAULT_ENCRYPTION_KEY.encode())
        return cls._cipher

    @classmethod
    def encrypt(cls, value: str) -> bytes:
        if value is None:
            return None
        return cls.get_cipher().encrypt(value.encode())

    @classmethod
    def decrypt(cls, value: bytes) -> str:
        if value is None:
            return None
        return cls.get_cipher().decrypt(value).decode()


class IdentityVaultService:
    @staticmethod
    def hash_identifier(id_type: str, value: str) -> str:
        raw = f"{id_type}:{value}:{settings.FUBT_SALT}"
        return hashlib.sha256(raw.encode()).hexdigest()

    @classmethod
    def store_identity(cls, national_id: str, phone: str, full_name: str,
                       county_code: str, dob: str = None) -> str:
        """Encrypts, hashes, stores PII, and returns the FUBT."""
        fubt = generate_fubt(county_code, national_id)

        EncryptedIdentityRecord.objects.update_or_create(
            fubt=fubt,
            defaults={
                'encrypted_national_id': EncryptionService.encrypt(national_id),
                'encrypted_phone': EncryptionService.encrypt(phone),
                'encrypted_full_name': EncryptionService.encrypt(full_name),
                'encrypted_dob': EncryptionService.encrypt(dob) if dob else None,
            }
        )

        # Register token mappings for reverse lookup
        TokenMapping.objects.get_or_create(
            fubt=fubt, id_type='NATIONAL_ID',
            id_hash=cls.hash_identifier('NATIONAL_ID', national_id),
            defaults={'is_primary': True}
        )
        TokenMapping.objects.get_or_create(
            fubt=fubt, id_type='PHONE',
            id_hash=cls.hash_identifier('PHONE', phone),
            defaults={'is_primary': False}
        )

        return fubt

    @classmethod
    def lookup_by_identifier(cls, id_type: str, value: str) -> str:
        """Returns the FUBT for a given national ID or phone."""
        hash_val = cls.hash_identifier(id_type, value)
        mapping = TokenMapping.objects.filter(id_type=id_type, id_hash=hash_val).first()
        return mapping.fubt if mapping else None

    @classmethod
    def get_identity(cls, fubt: str) -> dict:
        """Returns decrypted PII. ONLY call this from DPO/authorized services."""
        record = EncryptedIdentityRecord.objects.filter(fubt=fubt).first()
        if not record or record.is_redacted:
            return None

        return {
            'fubt': fubt,
            'national_id': EncryptionService.decrypt(record.encrypted_national_id),
            'phone': EncryptionService.decrypt(record.encrypted_phone),
            'full_name': EncryptionService.decrypt(record.encrypted_full_name),
            'dob': EncryptionService.decrypt(record.encrypted_dob) if record.encrypted_dob else None,
        }

    @classmethod
    def redact_identity(cls, fubt: str):
        """GDPR/DPA right to erasure | replaces PII with nulls."""
        from django.utils import timezone
        EncryptedIdentityRecord.objects.filter(fubt=fubt).update(
            is_redacted=True, redacted_at=timezone.now(),
            encrypted_national_id=None, encrypted_phone=None,
            encrypted_full_name=None, encrypted_dob=None, encrypted_gps_coords=None
        )
        logger.warning(f"PII redacted for FUBT {fubt}")