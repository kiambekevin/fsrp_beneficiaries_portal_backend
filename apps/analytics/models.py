from django.db import models
from apps.core.models import TimeStampedModel


class DashboardSnapshot(TimeStampedModel):
    """
    Pre-computed aggregations for dashboards.
    Refreshed nightly via Celery to keep dashboard API responses instant.
    """
    SNAPSHOT_TYPES = (
        ('NATIONAL_KPI', 'National KPIs'),
        ('COUNTY_KPI', 'County KPIs'),
        ('INTERVENTION_KPI', 'Intervention KPIs'),
        ('COOPERATIVE_KPI', 'Cooperative KPIs'),
        ('TREND', 'Time-Series Trend'),
    )

    snapshot_type = models.CharField(max_length=30, choices=SNAPSHOT_TYPES)
    county_code = models.CharField(max_length=10, blank=True, db_index=True)
    payload = models.JSONField(help_text="Aggregated data ready for the frontend")
    computed_at = models.DateTimeField(auto_now=True)
    valid_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('snapshot_type', 'county_code')
        indexes = [models.Index(fields=['snapshot_type', 'county_code'])]

    def __str__(self):
        return f"{self.snapshot_type} | {self.county_code or 'NATIONAL'}"


class MapAggregation(TimeStampedModel):
    """
    Pre-computed geographic data for the SVG map component.
    Stores generalized (500m grid or ward-level) counts.
    """
    county_code = models.CharField(max_length=10, db_index=True)
    ward = models.CharField(max_length=100, blank=True)
    grid_cell_id = models.CharField(max_length=50, blank=True)

    beneficiary_count = models.IntegerField(default=0)
    service_reached_count = models.IntegerField(default=0)
    is_suppressed = models.BooleanField(default=False, help_text="True if count < k-anonymity threshold")

    class Meta:
        unique_together = ('county_code', 'ward', 'grid_cell_id')