from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import MonitoringIndicator, IndicatorSnapshot, DataQualityIssue


@admin.register(MonitoringIndicator)
class MonitoringIndicatorAdmin(ModelAdmin):
    list_display = ('code', 'name', 'category', 'unit', 'target_value', 'is_active')
    list_filter = ('category', 'is_active')
    search_fields = ('code', 'name')


@admin.register(IndicatorSnapshot)
class IndicatorSnapshotAdmin(ModelAdmin):
    list_display = ('indicator', 'snapshot_date', 'county_code', 'value', 'trend')
    list_filter = ('trend', 'indicator', 'county_code')
    search_fields = ('indicator__code', 'county_code')
    date_hierarchy = 'snapshot_date'
    readonly_fields = ('created_at', 'updated_at')

    def has_add_permission(self, request):
        return False


@admin.register(DataQualityIssue)
class DataQualityIssueAdmin(ModelAdmin):
    list_display = ('issue_type', 'source_app', 'severity', 'is_resolved', 'created_at')
    list_filter = ('severity', 'is_resolved', 'source_app')
    search_fields = ('issue_type', 'source_ref', 'description')
    date_hierarchy = 'created_at'
    actions = ['mark_resolved']

    @admin.action(description="Mark selected issues as resolved")
    def mark_resolved(self, request, queryset):
        from django.utils import timezone
        queryset.update(is_resolved=True, resolved_at=timezone.now())