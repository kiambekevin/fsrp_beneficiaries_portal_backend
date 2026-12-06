from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import AccessAuditLog, RetentionPolicy, IncidentLog


@admin.register(AccessAuditLog)
class AccessAuditLogAdmin(ModelAdmin):
    list_display = ('occurred_at', 'actor_email', 'actor_role', 'action', 
                    'resource_type', 'sensitivity', 'response_status')
    list_filter = ('action', 'sensitivity', 'actor_role', 'resource_type')
    search_fields = ('actor_email', 'resource_id', 'request_path')
    date_hierarchy = 'occurred_at'
    readonly_fields = [f.name for f in AccessAuditLog._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False  # Immutable | only scheduled retention can purge


@admin.register(RetentionPolicy)
class RetentionPolicyAdmin(ModelAdmin):
    list_display = ('data_category', 'retention_days', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('data_category',)


@admin.register(IncidentLog)
class IncidentLogAdmin(ModelAdmin):
    list_display = ('incident_id', 'title', 'severity', 'status', 
                    'detected_at', 'reported_to_odpc_at')
    list_filter = ('severity', 'status')
    search_fields = ('incident_id', 'title', 'handled_by')
    date_hierarchy = 'detected_at'
    readonly_fields = ('incident_id', 'detected_at', 'created_at', 'updated_at')

    fieldsets = (
        ('Incident Info', {'fields': ('incident_id', 'title', 'description')}),
        ('Classification', {'fields': ('severity', 'status')}),
        ('Timeline', {'fields': ('detected_at', 'contained_at', 'reported_to_odpc_at')}),
        ('Impact', {'fields': ('affected_fubts',)}),
        ('Resolution', {'fields': ('root_cause', 'remediation', 'handled_by')}),
    )