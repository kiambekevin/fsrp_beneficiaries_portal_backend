from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import TraceabilityLink, TraceabilityChain


@admin.register(TraceabilityLink)
class TraceabilityLinkAdmin(ModelAdmin):
    list_display = ('fubt', 'link_type', 'source_app', 'source_ref', 'occurred_at')
    list_filter = ('link_type', 'source_app')
    search_fields = ('fubt', 'source_ref', 'target_ref')
    date_hierarchy = 'occurred_at'
    readonly_fields = ('created_at', 'updated_at')

    def has_add_permission(self, request):
        return False  # Created via TraceabilityService

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(TraceabilityChain)
class TraceabilityChainAdmin(ModelAdmin):
    list_display = ('fubt', 'total_interventions', 'first_intervention_date', 
                    'last_intervention_date', 'last_updated')
    search_fields = ('fubt',)
    readonly_fields = ('last_updated',)

    def has_add_permission(self, request):
        return False