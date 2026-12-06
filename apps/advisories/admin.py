from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline
from .models import AdvisoryCampaign, DeliveryReceipt, DigitalEngagementMetric


class DeliveryReceiptInline(TabularInline):
    model = DeliveryReceipt
    extra = 0
    fields = ('fubt', 'channel', 'phone_masked', 'status', 'sent_at')
    readonly_fields = ('fubt', 'phone_masked', 'sent_at')
    can_delete = False
    max_num = 20


@admin.register(AdvisoryCampaign)
class AdvisoryCampaignAdmin(ModelAdmin):
    list_display = ('campaign_id', 'title', 'advisory_type', 'severity', 
                    'status', 'source_system', 'sent_at')
    list_filter = ('advisory_type', 'severity', 'status', 'source_system')
    search_fields = ('campaign_id', 'title')
    readonly_fields = ('campaign_id', 'sent_at', 'created_at', 'updated_at')
    inlines = [DeliveryReceiptInline]


@admin.register(DeliveryReceipt)
class DeliveryReceiptAdmin(ModelAdmin):
    list_display = ('campaign', 'fubt', 'channel', 'status', 'sent_at', 'delivered_at')
    list_filter = ('channel', 'status')
    search_fields = ('fubt',)
    date_hierarchy = 'sent_at'
    readonly_fields = ('phone_masked', 'sent_at', 'delivered_at', 'external_message_id')

    def has_add_permission(self, request):
        return False


@admin.register(DigitalEngagementMetric)
class DigitalEngagementMetricAdmin(ModelAdmin):
    list_display = ('date', 'county_code', 'advisories_sent', 'delivered', 'failed', 'opted_out')
    list_filter = ('county_code',)
    date_hierarchy = 'date'
    readonly_fields = ('created_at', 'updated_at')