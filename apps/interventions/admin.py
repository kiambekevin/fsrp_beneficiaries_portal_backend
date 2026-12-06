from django.contrib import admin
from import_export.admin import ImportExportModelAdmin
from unfold.admin import ModelAdmin
from unfold.contrib.import_export.forms import ExportForm, ImportForm

from .models import (
    Program, InterventionType, DeliveryEvent,
    RecommendationReceipt, ReviewFlag,
)
from .resources import DeliveryEventResource


@admin.register(Program)
class ProgramAdmin(ModelAdmin):
    list_display = ('code', 'name', 'is_active', 'start_date', 'end_date')
    list_filter = ('is_active',)
    search_fields = ('code', 'name')


@admin.register(InterventionType)
class InterventionTypeAdmin(ModelAdmin):
    list_display = ('code', 'name', 'owner_app', 'data_source_system', 'requires_consent', 'is_active')
    list_filter = ('owner_app', 'requires_consent', 'is_active')
    search_fields = ('code', 'name')
    list_editable = ('is_active',)


@admin.register(DeliveryEvent)
class DeliveryEventAdmin(ImportExportModelAdmin, ModelAdmin):
    resource_class = DeliveryEventResource
    import_form_class = ImportForm
    export_form_class = ExportForm

    list_display = (
        'fubt', 'intervention_type', 'event_date', 'county_code',
        'ward', 'status', 'data_source',
    )
    list_filter = ('intervention_type', 'status', 'county_code', 'data_source')
    search_fields = ('fubt', 'batch_number')
    date_hierarchy = 'event_date'
    readonly_fields = ('created_at', 'updated_at')
    list_per_page = 50

    fieldsets = (
        ('Beneficiary', {'fields': ('fubt',)}),
        ('Intervention', {'fields': ('intervention_type', 'program')}),
        ('Delivery Details', {
            'fields': ('event_date', 'status', 'county_code', 'ward',
                       'quantity', 'unit', 'batch_number')
        }),
        ('Source', {'fields': ('data_source', 'notes')}),
        ('Audit', {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(RecommendationReceipt)
class RecommendationReceiptAdmin(ModelAdmin):
    list_display = (
        'fubt', 'recommendation_type', 'source_system',
        'delivery_channel', 'delivered_at',
    )
    list_filter = ('recommendation_type', 'source_system', 'delivery_channel')
    search_fields = ('fubt',)
    date_hierarchy = 'delivered_at'


@admin.register(ReviewFlag)
class ReviewFlagAdmin(ModelAdmin):
    list_display = ('delivery_event', 'reason', 'flagged_by', 'is_resolved', 'created_at')
    list_filter = ('is_resolved', 'flagged_by')
    search_fields = ('reason', 'delivery_event__fubt')
    readonly_fields = ('created_at',)
    actions = ['mark_resolved']

    @admin.action(description='Mark selected flags as resolved')
    def mark_resolved(self, request, queryset):
        from django.utils import timezone
        queryset.update(is_resolved=True, resolved_at=timezone.now())