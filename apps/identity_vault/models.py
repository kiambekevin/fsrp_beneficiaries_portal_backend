from django.db import models
from apps.core.models import TimeStampedModel

class EncryptedIdentityRecord(TimeStampedModel):
    """
    Stores encrypted PII. Access is restricted to DPO/Vault services only.
    All fields here are sensitive and must be encrypted at rest.
    """
    fubt = models.CharField(max_length=64, unique=True, db_index=True)
    encrypted_national_id = models.BinaryField()
    encrypted_phone = models.BinaryField()
    encrypted_full_name = models.BinaryField()
    encrypted_dob = models.BinaryField(null=True, blank=True)
    encrypted_gps_coords = models.BinaryField(null=True, blank=True)
    
    encryption_key_version = models.CharField(max_length=20, default='v1')
    is_redacted = models.BooleanField(default=False)
    redacted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Encrypted Identity Record"
        verbose_name_plural = "Encrypted Identity Records"


class TokenMapping(TimeStampedModel):
    """
    Allows reverse lookup: from a hashed identifier to FUBT.
    Used when KIAMIS sends an update by national ID.
    """
    fubt = models.CharField(max_length=64, db_index=True)
    id_type = models.CharField(max_length=30)  # NATIONAL_ID, KIAMIS_FARMER_ID, PHONE
    id_hash = models.CharField(max_length=128, db_index=True)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('id_type', 'id_hash')
        indexes = [models.Index(fields=['fubt', 'id_type'])]