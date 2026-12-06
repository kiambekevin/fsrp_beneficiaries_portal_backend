from celery import shared_task
from .services import AnalyticsEngine, MapAggregationEngine
import logging

logger = logging.getLogger(__name__)


@shared_task
def refresh_dashboard_snapshots():
    """Nightly Celery beat task | refresh all dashboards."""
    try:
        AnalyticsEngine.refresh_all_snapshots()
        MapAggregationEngine.rebuild_map_data()
        logger.info("Analytics snapshots refreshed successfully.")
    except Exception as e:
        logger.exception(f"Snapshot refresh failed: {e}")