from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline
from .models import AgtechPartner, DataProcessingAgreement, APICredential, EngagementLog


class DPAInline(TabularInline):
    model = DataProcessingAgreement
    extra = 0
    fields = ('signed_date', 'expires_at', 'is_active', 'document_url')


class APICredentialInline(TabularInline):
    model = APICredential
    extra = 0
    fields = ('key_prefix', 'is_active', 'last_used_at', 'expires_at')
    readonly_fields = ('key_prefix', 'last_used_at')


@admin.register(AgtechPartner)
class AgtechPartnerAdmin(ModelAdmin):
    list_display = ('partner_id', 'name', 'focus_area', 'pathway', 'status', 'contact_email')
    list_filter = ('status', 'pathway', 'focus_area')
    search_fields = ('partner_id', 'name', 'contact_email')
    inlines = [DPAInline, APICredentialInline]


@admin.register(DataProcessingAgreement)
class DPAAdmin(ModelAdmin):
    list_display = ('partner', 'signed_date', 'expires_at', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('partner__name',)


@admin.register(APICredential)
class APICredentialAdmin(ModelAdmin):
    list_display = ('key_prefix', 'partner', 'is_active', 'last_used_at', 'expires_at')
    list_filter = ('is_active',)
    search_fields = ('key_prefix', 'partner__name')
    readonly_fields = ('key_prefix', 'hashed_secret', 'last_used_at')


@admin.register(EngagementLog)
class EngagementLogAdmin(ModelAdmin):
    list_display = ('fubt', 'partner', 'event_type', 'consent_verified', 'occurred_at')
    list_filter = ('event_type', 'consent_verified', 'partner')
    search_fields = ('fubt', 'external_reference')
    date_hierarchy = 'occurred_at'
    readonly_fields = ('created_at', 'updated_at')