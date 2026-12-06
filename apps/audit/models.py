from django.db import models
from apps.core.models import TimeStampedModel


class AccessAuditLog(TimeStampedModel):
    """
    Immutable log of every sensitive data access.
    Rows are never updated or deleted (enforced at DB level with triggers).
    """
    ACTIONS = (
        ('VIEW', 'View'),
        ('CREATE', 'Create'),
        ('UPDATE', 'Update'),
        ('DELETE', 'Delete'),
        ('EXPORT', 'Export'),
        ('REDACT', 'Redact PII'),
        ('LOGIN', 'Login'),
        ('LOGOUT', 'Logout'),
    )
    SENSITIVITY = (
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
        ('CRITICAL', 'Critical'),
    )

    actor_email = models.CharField(max_length=200, db_index=True)
    actor_role = models.CharField(max_length=20)
    action = models.CharField(max_length=20, choices=ACTIONS)
    resource_type = models.CharField(max_length=50)  # Beneficiary, DeliveryEvent, VaultRecord
    resource_id = models.CharField(max_length=100, blank=True)
    sensitivity = models.CharField(max_length=20, choices=SENSITIVITY, default='MEDIUM')
    reason = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    request_path = models.CharField(max_length=500, blank=True)
    request_method = models.CharField(max_length=10, blank=True)
    response_status = models.IntegerField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    occurred_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-occurred_at']
        indexes = [
            models.Index(fields=['actor_email', 'occurred_at']),
            models.Index(fields=['resource_type', 'resource_id']),
            models.Index(fields=['action', 'sensitivity']),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            raise PermissionError("AccessAuditLog rows are immutable.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("AccessAuditLog rows cannot be deleted.")


class RetentionPolicy(TimeStampedModel):
    """Defines how long different data categories are retained."""
    data_category = models.CharField(max_length=50, unique=True)  # AUDIT_LOGS, EXPORTS, PII
    retention_days = models.IntegerField()
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.data_category}: {self.retention_days}d"


class IncidentLog(TimeStampedModel):
    """Data breach register (DPA 2019, Sec. 43)."""
    SEVERITY = (('LOW', 'Low'), ('MEDIUM', 'Medium'), ('HIGH', 'High'), ('CRITICAL', 'Critical'))
    STATUS = (('OPEN', 'Open'), ('INVESTIGATING', 'Investigating'), ('CONTAINED', 'Contained'), ('CLOSED', 'Closed'))

    incident_id = models.CharField(max_length=30, unique=True)
    title = models.CharField(max_length=200)
    description = models.TextField()
    severity = models.CharField(max_length=20, choices=SEVERITY, default='MEDIUM')
    status = models.CharField(max_length=20, choices=STATUS, default='OPEN')
    detected_at = models.DateTimeField()
    contained_at = models.DateTimeField(null=True, blank=True)
    reported_to_odpc_at = models.DateTimeField(null=True, blank=True, help_text="Must be within 72h per DPA")
    affected_fubts = models.JSONField(default=list)
    root_cause = models.TextField(blank=True)
    remediation = models.TextField(blank=True)
    handled_by = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ['-detected_at']