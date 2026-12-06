from django.db import models
from apps.core.models import TimeStampedModel


class AgtechPartner(TimeStampedModel):
    STATUS = (('PENDING', 'Pending'), ('LIVE', 'Live'), ('SUSPENDED', 'Suspended'))
    PATHWAYS = (('1', 'Pathway 1'), ('2', 'Pathway 2 (OMFP)'))

    partner_id = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=200)
    focus_area = models.CharField(max_length=100)  # Digital Extension, Credit, etc.
    county_coverage = models.CharField(max_length=200, blank=True)
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=20, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default='PENDING')
    pathway = models.CharField(max_length=2, choices=PATHWAYS, default='2')

    def __str__(self):
        return f"{self.partner_id} - {self.name}"


class DataProcessingAgreement(TimeStampedModel):
    partner = models.ForeignKey(AgtechPartner, on_delete=models.CASCADE, related_name='dpa')
    signed_date = models.DateField()
    expires_at = models.DateField(null=True, blank=True)
    document_url = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)


class APICredential(TimeStampedModel):
    partner = models.ForeignKey(AgtechPartner, on_delete=models.CASCADE, related_name='credentials')
    key_prefix = models.CharField(max_length=20, db_index=True)  # for fast lookup
    hashed_secret = models.CharField(max_length=128)
    scopes = models.JSONField(default=list)  # ['read:farmers', 'write:events']
    is_active = models.BooleanField(default=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)


class EngagementLog(TimeStampedModel):
    """Records every interaction between an agtech and a beneficiary."""
    EVENT_TYPES = (
        ('APMS', 'Agripreneur Management'),
        ('ADVISORY', 'Advisory Delivered'),
        ('MARKET', 'Market Linkage'),
        ('FLID', 'FLID Enrollment'),
        ('OMFP', 'OMFP Pathway 2'),
        ('TIMPS', 'Digitized TIMP'),
    )

    partner = models.ForeignKey(AgtechPartner, on_delete=models.CASCADE)
    fubt = models.CharField(max_length=64, db_index=True)
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES)
    consent_verified = models.BooleanField(default=False)
    payload = models.JSONField(default=dict)
    occurred_at = models.DateTimeField(db_index=True)
    external_reference = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ['-occurred_at']