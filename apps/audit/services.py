from django.utils import timezone
from datetime import timedelta
from .models import AccessAuditLog, RetentionPolicy, IncidentLog
import logging

logger = logging.getLogger(__name__)


class AuditService:
    @staticmethod
    def log_event(actor_email, actor_role, action, resource_type,
                  resource_id='', sensitivity='MEDIUM', reason='', metadata=None):
        """Manually log an audit event (for actions not covered by middleware)."""
        return AccessAuditLog.objects.create(
            actor_email=actor_email,
            actor_role=actor_role,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            sensitivity=sensitivity,
            reason=reason,
            metadata=metadata or {},
        )


class RetentionService:
    @staticmethod
    def purge_expired_audit_logs():
        """Deletes audit logs older than the retention policy."""
        policy = RetentionPolicy.objects.filter(data_category='AUDIT_LOGS', is_active=True).first()
        if not policy:
            return 0

        cutoff = timezone.now() - timedelta(days=policy.retention_days)
        # Bypass the immutability check with direct DB delete
        count, _ = AccessAuditLog.objects.filter(occurred_at__lt=cutoff)._raw_delete(
            AccessAuditLog.objects.db
        )
        logger.info(f"Purged {count} audit logs older than {policy.retention_days} days.")
        return count

    @staticmethod
    def purge_expired_exports():
        from apps.reports.services import ReportGenerator
        ReportGenerator.cleanup_expired()


class BreachReportService:
    @staticmethod
    def create_incident(title, description, severity, affected_fubts, handled_by):
        import uuid
        incident = IncidentLog.objects.create(
            incident_id=f"INC-{uuid.uuid4().hex[:8].upper()}",
            title=title,
            description=description,
            severity=severity,
            detected_at=timezone.now(),
            affected_fubts=affected_fubts,
            handled_by=handled_by,
        )
        # DPA 2019: must notify ODPC within 72 hours
        logger.critical(
            f"[BREACH] {incident.incident_id} created. "
            f"Must report to ODPC by {(timezone.now() + timedelta(hours=72)).isoformat()}"
        )
        return incident