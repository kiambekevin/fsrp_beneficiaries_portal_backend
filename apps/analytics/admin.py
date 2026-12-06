from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import DashboardSnapshot, MapAggregation


@admin.register(DashboardSnapshot)
class DashboardSnapshotAdmin(ModelAdmin):
    list_display = ('snapshot_type', 'county_code', 'computed_at')
    list_filter = ('snapshot_type', 'county_code')
    readonly_fields = ('computed_at', 'created_at', 'updated_at')

    def has_add_permission(self, request):
        return False  # Refreshed via Celery

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(MapAggregation)
class MapAggregationAdmin(ModelAdmin):
    list_display = ('county_code', 'ward', 'beneficiary_count', 'service_reached_count', 'is_suppressed')
    list_filter = ('county_code', 'is_suppressed')
    search_fields = ('county_code', 'ward', 'grid_cell_id')

    def has_add_permission(self, request):
        return False