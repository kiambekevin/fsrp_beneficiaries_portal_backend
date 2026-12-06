from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import PrivacyNoticeVersion, ConsentRecord, DataSubjectRequest

@admin.register(PrivacyNoticeVersion)
class PrivacyNoticeVersionAdmin(ModelAdmin):
    list_display = ('version', 'effective_from', 'is_current')
    list_filter = ('is_current',)
    search_fields = ('version',)


@admin.register(ConsentRecord)
class ConsentRecordAdmin(ModelAdmin):
    list_display = ('fubt', 'purpose', 'channel', 'is_granted', 'granted_at', 'withdrawn_at')
    list_filter = ('purpose', 'channel', 'is_granted')
    search_fields = ('fubt',)
    readonly_fields = ('created_at', 'updated_at', 'ip_address', 'user_agent')

    def has_add_permission(self, request):
        return False  # Created via API/Consent Engine


@admin.register(DataSubjectRequest)
class DataSubjectRequestAdmin(ModelAdmin):
    list_display = ('request_id', 'request_type', 'status', 'fubt', 'submitted_at', 'sla_deadline')
    list_filter = ('request_type', 'status')
    search_fields = ('request_id', 'fubt')
    readonly_fields = ('request_id', 'submitted_at', 'sla_deadline')

    actions = ['mark_fulfilled', 'mark_rejected']

    @admin.action(description="Mark selected requests as FULFILLED")
    def mark_fulfilled(self, request, queryset):
        from django.utils import timezone
        queryset.update(status='FULFILLED', resolved_at=timezone.now(), handled_by=request.user.email)

    @admin.action(description="Mark selected requests as REJECTED")
    def mark_rejected(self, request, queryset):
        queryset.update(status='REJECTED', resolved_at=timezone.now(), handled_by=request.user.email)