from django.db import models
from apps.core.models import TimeStampedModel
from apps.beneficiaries.models import BeneficiaryProfile


class Program(TimeStampedModel):
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.code} - {self.name}"


class InterventionType(TimeStampedModel):
    """
    Central registry for ALL 13 FSRP interventions.
    """
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=100)
    owner_app = models.CharField(max_length=50)
    data_source_system = models.CharField(max_length=100, blank=True)
    requires_consent = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.code


class DeliveryEvent(TimeStampedModel):
    """
    Records the delivery of an intervention to a beneficiary.
    Used for traceability and monitoring.
    """
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('DELIVERED', 'Delivered'),
        ('VERIFIED', 'Verified'),
        ('REJECTED', 'Rejected'),
    )

    fubt = models.CharField(max_length=64, db_index=True)
    intervention_type = models.ForeignKey(InterventionType, on_delete=models.PROTECT)
    program = models.ForeignKey(Program, on_delete=models.SET_NULL, null=True, blank=True)
    
    event_date = models.DateField(db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DELIVERED')
    county_code = models.CharField(max_length=10, db_index=True)
    ward = models.CharField(max_length=100, blank=True)
    
    quantity = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    unit = models.CharField(max_length=20, blank=True)
    batch_number = models.CharField(max_length=100, blank=True)
    
    data_source = models.CharField(max_length=50, blank=True)
    raw_payload = models.JSONField(default=dict, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['fubt', 'intervention_type']),
            models.Index(fields=['county_code', 'event_date']),
        ]

    def __str__(self):
        return f"{self.fubt} - {self.intervention_type.code}"


class RecommendationReceipt(TimeStampedModel):
    """
    Captures KALRO/DCAS recommendations delivered to a farmer (Fertilizer, Soil, etc.)
    """
    fubt = models.CharField(max_length=64, db_index=True)
    recommendation_type = models.CharField(max_length=50)  # SOIL, FERTILIZER, PEST, CLIMATE
    source_system = models.CharField(max_length=50)  # KALRO, DCAS
    payload = models.JSONField()
    delivered_at = models.DateTimeField()
    delivery_channel = models.CharField(max_length=20)  # SMS, USSD, APP, VOICE
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-delivered_at']


class ReviewFlag(TimeStampedModel):
    """
    Human-in-the-loop review queue for anomalies detected in delivery events.
    """
    delivery_event = models.ForeignKey(DeliveryEvent, on_delete=models.CASCADE, related_name='flags')
    reason = models.CharField(max_length=200)
    flagged_by = models.CharField(max_length=100, default='SYSTEM')
    is_resolved = models.BooleanField(default=False)
    resolution_note = models.TextField(blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)