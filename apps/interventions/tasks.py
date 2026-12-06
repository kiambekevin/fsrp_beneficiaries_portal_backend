from celery import shared_task
from .models import DeliveryEvent, InterventionType
from .services import AnomalyDetector
import logging

logger = logging.getLogger(__name__)

@shared_task
def scan_delivery_anomalies(event_id):
    """Celery task to scan a newly created event for anomalies."""
    try:
        event = DeliveryEvent.objects.get(id=event_id)
        flags = AnomalyDetector.check_event(event)
        logger.info(f"Scanned event {event_id}, found {len(flags)} flags")
    except DeliveryEvent.DoesNotExist:
        pass

@shared_task
def sync_pmis_records():
    """
    Placeholder for syncing with MoALD PMIS system.
    """
    pmis_type = InterventionType.objects.filter(code='PMIS_TRACKED').first()
    logger.info("PMIS sync job started...")
    # Actual API call logic goes here
    return "PMIS sync completed"