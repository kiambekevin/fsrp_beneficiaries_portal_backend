from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import CallCenterInteraction, CallbackQueue


@admin.register(CallCenterInteraction)
class CallCenterInteractionAdmin(ModelAdmin):
    list_display = ('interaction_id', 'fubt', 'channel', 'topic', 'agent_id', 
                    'outcome', 'duration_seconds', 'occurred_at')
    list_filter = ('channel', 'topic', 'outcome', 'escalation_flag')
    search_fields = ('interaction_id', 'fubt', 'agent_id', 'caller_phone_masked')
    date_hierarchy = 'occurred_at'
    readonly_fields = ('interaction_id', 'caller_phone_masked', 'occurred_at', 
                       'recording_hash', 'created_at', 'updated_at')


@admin.register(CallbackQueue)
class CallbackQueueAdmin(ModelAdmin):
    list_display = ('interaction', 'scheduled_at', 'assigned_to', 'is_completed')
    list_filter = ('is_completed',)
    search_fields = ('assigned_to', 'interaction__fubt')
    date_hierarchy = 'scheduled_at'
    actions = ['mark_completed']

    @admin.action(description="Mark selected callbacks as completed")
    def mark_completed(self, request, queryset):
        from django.utils import timezone
        queryset.update(is_completed=True, completed_at=timezone.now())