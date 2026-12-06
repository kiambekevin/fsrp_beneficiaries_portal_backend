from celery import shared_task
from .services import ReportGenerator
import logging

logger = logging.getLogger(__name__)


@shared_task
def cleanup_expired_reports():
    ReportGenerator.cleanup_expired()
    logger.info("Expired reports cleaned up.")