from django.db import models
from apps.core.models import TimeStampedModel


class CallCenterInteraction(TimeStampedModel):
    """
    Records all inbound and outbound calls to the FSRP call center.
    """
    CHANNELS = (('INBOUND', 'Inbound'), ('OUTBOUND', 'Outbound'))
    OUTCOMES = (
        ('RESOLVED', 'Resolved'),
        ('ESCALATED', 'Escalated'),
        ('CALLBACK', 'Callback Scheduled'),
        ('UNRESOLVED', 'Unresolved'),
    )
    TOPICS = (
        ('ADVISORY', 'Advisory Query'),
        ('PAYMENT', 'Payment / Subsidy'),
        ('REGISTRATION', 'Registration'),
        ('VACCINATION', 'Vaccination'),
        ('COMPLAINT', 'Complaint'),
        ('OTHER', 'Other'),
    )

    interaction_id = models.CharField(max_length=30, unique=True)
    fubt = models.CharField(max_length=64, db_index=True, blank=True)
    caller_phone_masked = models.CharField(max_length=20)
    channel = models.CharField(max_length=20, choices=CHANNELS)
    topic = models.CharField(max_length=30, choices=TOPICS)
    agent_id = models.CharField(max_length=50)
    duration_seconds = models.IntegerField(default=0)
    outcome = models.CharField(max_length=20, choices=OUTCOMES, default='RESOLVED')
    escalation_flag = models.BooleanField(default=False)
    consent_verified = models.BooleanField(default=False)
    recording_hash = models.CharField(max_length=64, blank=True)  # SHA-256 of recording, not the file itself
    notes = models.TextField(blank=True)
    occurred_at = models.DateTimeField(db_index=True)

    class Meta:
        ordering = ['-occurred_at']
        indexes = [
            models.Index(fields=['fubt', 'topic']),
            models.Index(fields=['agent_id', 'occurred_at']),
        ]


class CallbackQueue(TimeStampedModel):
    """Follow-up tasks for unresolved calls."""
    interaction = models.ForeignKey(CallCenterInteraction, on_delete=models.CASCADE)
    scheduled_at = models.DateTimeField()
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    assigned_to = models.CharField(max_length=50, blank=True)
    notes = models.TextField(blank=True)