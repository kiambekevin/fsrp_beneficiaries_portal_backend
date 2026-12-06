from django.core.management.base import BaseCommand
from apps.analytics.services import AnalyticsEngine, MapAggregationEngine

class Command(BaseCommand):
    help = 'Refreshes all analytics snapshots for the dashboard'

    def handle(self, *args, **kwargs):
        self.stdout.write("Refreshing KPIs...")
        AnalyticsEngine.refresh_all_snapshots()
        
        self.stdout.write("Refreshing Map Data...")
        MapAggregationEngine.rebuild_map_data()
        
        self.stdout.write(self.style.SUCCESS("Successfully refreshed all analytics snapshots."))