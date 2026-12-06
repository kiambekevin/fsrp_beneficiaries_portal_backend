from django.db import models
from apps.core.models import TimeStampedModel


class AdvisoryCampaign(TimeStampedModel):
    CHANNELS = (('SMS', 'SMS'), ('USSD', 'USSD'), ('VOICE', 'Voice'), ('APP', 'Mobile App'))
    STATUS = (('DRAFT', 'Draft'), ('SENDING', 'Sending'), ('COMPLETED', 'Completed'), ('FAILED', 'Failed'))
    SEVERITY = (('LOW', 'Low'), ('MEDIUM', 'Medium'), ('HIGH', 'High'), ('CRITICAL', 'Critical'))

    campaign_id = models.CharField(max_length=50, unique=True)
    title = models.CharField(max_length=200)
    body = models.TextField()
    advisory_type = models.CharField(max_length=50)  # PEST_ALERT, WEATHER, PROGRAM
    severity = models.CharField(max_length=20, choices=SEVERITY, default='MEDIUM')
    channels = models.JSONField(default=list)  # ['SMS', 'USSD']
    target_counties = models.JSONField(default=list)
    source_system = models.CharField(max_length=50, default='DCAS')  # DCAS, KMD, KALRO
    status = models.CharField(max_length=20, choices=STATUS, default='DRAFT')
    scheduled_at = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.campaign_id} - {self.title}"


class DeliveryReceipt(TimeStampedModel):
    DELIVERY_STATUS = (
        ('SENT', 'Sent'),
        ('DELIVERED', 'Delivered'),
        ('FAILED', 'Failed'),
        ('OPTED_OUT', 'Opted Out'),
    )

    campaign = models.ForeignKey(AdvisoryCampaign, on_delete=models.CASCADE, related_name='receipts')
    fubt = models.CharField(max_length=64, db_index=True)
    channel = models.CharField(max_length=20)
    phone_masked = models.CharField(max_length=20)  # Masked phone for audit
    status = models.CharField(max_length=20, choices=DELIVERY_STATUS)
    external_message_id = models.CharField(max_length=100, blank=True)
    sent_at = models.DateTimeField(auto_now_add=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)

    class Meta:
        indexes = [models.Index(fields=['campaign', 'status'])]


class DigitalEngagementMetric(TimeStampedModel):
    """Aggregated daily metrics for dashboards."""
    date = models.DateField(db_index=True)
    county_code = models.CharField(max_length=10, blank=True)
    advisories_sent = models.IntegerField(default=0)
    delivered = models.IntegerField(default=0)
    failed = models.IntegerField(default=0)
    opted_out = models.IntegerField(default=0)

    class Meta:
        unique_together = ('date', 'county_code')