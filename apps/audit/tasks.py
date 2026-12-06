from celery import shared_task
from .services import RetentionService
import logging

logger = logging.getLogger(__name__)


@shared_task
def purge_expired_audit_logs():
    RetentionService.purge_expired_audit_logs()


@shared_task
def purge_expired_exports():
    RetentionService.purge_expired_exports()