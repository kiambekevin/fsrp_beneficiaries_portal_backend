from django.db import models
from apps.core.models import TimeStampedModel


class PrivacyNoticeVersion(TimeStampedModel):
    version = models.CharField(max_length=20, unique=True)
    content_hash = models.CharField(max_length=64)
    effective_from = models.DateTimeField()
    is_current = models.BooleanField(default=False)

    def __str__(self):
        return self.version


class ConsentRecord(TimeStampedModel):
    CHANNELS = (
        ('USSD', 'USSD (*XXX#)'),
        ('SMS', 'SMS Reply'),
        ('APP', 'Mobile App'),
        ('IN_PERSON', 'In-Person Form'),
        ('API', 'API (Agtech)'),
    )
    PURPOSES = (
        ('DATA_COLLECTION', 'Data Collection'),
        ('SERVICE_DELIVERY', 'Service Delivery'),
        ('THIRD_PARTY_SHARING', 'Third Party Sharing'),
        ('RESEARCH', 'Research & Analytics'),
        ('MARKETING', 'Marketing & Advisories'),
    )

    fubt = models.CharField(max_length=64, db_index=True)
    purpose = models.CharField(max_length=30, choices=PURPOSES)
    channel = models.CharField(max_length=20, choices=CHANNELS)
    consent_version = models.ForeignKey(PrivacyNoticeVersion, on_delete=models.PROTECT)
    is_granted = models.BooleanField(default=True)
    granted_at = models.DateTimeField(auto_now_add=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)

    class Meta:
        indexes = [models.Index(fields=['fubt', 'purpose', 'is_granted'])]

    def is_active(self):
        return self.is_granted and self.withdrawn_at is None


class DataSubjectRequest(TimeStampedModel):
    REQUEST_TYPES = (
        ('ACCESS', 'Right to Access'),
        ('RECTIFY', 'Right to Rectify'),
        ('ERASE', 'Right to Erasure'),
        ('OBJECT', 'Right to Object'),
        ('PORTABILITY', 'Right to Data Portability'),
    )
    STATUSES = (
        ('PENDING', 'Pending'),
        ('IN_PROGRESS', 'In Progress'),
        ('FULFILLED', 'Fulfilled'),
        ('REJECTED', 'Rejected'),
    )

    request_id = models.CharField(max_length=30, unique=True)
    fubt = models.CharField(max_length=64, db_index=True)
    request_type = models.CharField(max_length=20, choices=REQUEST_TYPES)
    status = models.CharField(max_length=20, choices=STATUSES, default='PENDING')
    description = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    sla_deadline = models.DateTimeField()  # DPA: 30 days
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolution_notes = models.TextField(blank=True)
    handled_by = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ['-submitted_at']