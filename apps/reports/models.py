from django.db import models
from apps.core.models import TimeStampedModel


class ReportJob(TimeStampedModel):
    FORMATS = (('CSV', 'CSV'), ('XLSX', 'Excel'), ('PDF', 'PDF'))
    STATUSES = (
        ('QUEUED', 'Queued'),
        ('RUNNING', 'Running'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
    )
    REPORT_TYPES = (
        ('BENEFICIARIES', 'Beneficiary List'),
        ('INTERVENTIONS', 'Intervention Log'),
        ('COOPERATIVES', 'Cooperative Summary'),
        ('ADVISORIES', 'Advisory Campaign Report'),
        ('TRACEABILITY', 'Traceability Chain'),
    )

    job_id = models.CharField(max_length=40, unique=True, db_index=True)
    report_type = models.CharField(max_length=30, choices=REPORT_TYPES)
    file_format = models.CharField(max_length=10, choices=FORMATS)
    filters = models.JSONField(default=dict)
    status = models.CharField(max_length=20, choices=STATUSES, default='QUEUED')

    requested_by = models.CharField(max_length=100)
    requested_by_role = models.CharField(max_length=20, blank=True)

    row_count = models.IntegerField(null=True, blank=True)
    file_path = models.CharField(max_length=500, blank=True)
    file_size_bytes = models.BigIntegerField(null=True, blank=True)
    download_token = models.CharField(max_length=100, blank=True, db_index=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    error_message = models.TextField(blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['requested_by', 'report_type'])]

    def __str__(self):
        return f"{self.job_id} | {self.report_type} | {self.status}"


class ReportTemplate(TimeStampedModel):
    """Pre-defined report templates for scheduled/automated reports."""
    name = models.CharField(max_length=100, unique=True)
    report_type = models.CharField(max_length=30, choices=ReportJob.REPORT_TYPES)
    file_format = models.CharField(max_length=10, choices=ReportJob.FORMATS)
    default_filters = models.JSONField(default=dict)
    schedule_cron = models.CharField(max_length=50, blank=True, help_text="e.g., '0 6 * * *' for daily at 6am")
    recipients = models.JSONField(default=list)
    is_active = models.BooleanField(default=True)