from django.db import models
from apps.core.models import TimeStampedModel


class MonitoringIndicator(TimeStampedModel):
    """Configurable KPI definitions used across dashboards."""
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=50)  # REACH, ADOPTION, INCLUSION
    unit = models.CharField(max_length=20, blank=True)  # count, %, KES
    target_value = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.code} - {self.name}"


class IndicatorSnapshot(TimeStampedModel):
    """Time-series snapshot of an indicator's value at a given date."""
    indicator = models.ForeignKey(MonitoringIndicator, on_delete=models.CASCADE, related_name='snapshots')
    snapshot_date = models.DateField(db_index=True)
    county_code = models.CharField(max_length=10, blank=True)
    value = models.DecimalField(max_digits=15, decimal_places=2)
    previous_value = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    trend = models.CharField(max_length=10, choices=(('UP', 'Up'), ('DOWN', 'Down'), ('FLAT', 'Flat')), default='FLAT')
    metadata = models.JSONField(default=dict)

    class Meta:
        unique_together = ('indicator', 'snapshot_date', 'county_code')
        ordering = ['-snapshot_date']


class DataQualityIssue(TimeStampedModel):
    """Logs data quality problems (missing fields, duplicates, anomalies)."""
    SEVERITY = (('LOW', 'Low'), ('MEDIUM', 'Medium'), ('HIGH', 'High'), ('CRITICAL', 'Critical'))

    issue_type = models.CharField(max_length=50)  # DUPLICATE, MISSING_FIELD, OUTLIER
    source_app = models.CharField(max_length=50)
    source_ref = models.CharField(max_length=100)
    severity = models.CharField(max_length=20, choices=SEVERITY, default='MEDIUM')
    description = models.TextField()
    is_resolved = models.BooleanField(default=False)
    resolved_at = models.DateTimeField(null=True, blank=True)