from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display

from .models import Organization, Leadership, BeneficiaryAffiliation


# ============================================================
# INLINES
# ============================================================
class LeadershipInline(TabularInline):
    model = Leadership
    extra = 0
    fields = (
        'role', 'fubt', 'full_name', 'phone',
        'term_start', 'term_end', 'is_active',
    )
    readonly_fields = ('created_at', 'updated_at')
    autocomplete_fields = ()
    ordering = ('role',)
    show_change_link = True

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('organization')


class AffiliationInline(TabularInline):
    model = BeneficiaryAffiliation
    extra = 0
    fields = (
        'fubt', 'affiliation_type', 'shares_held',
        'joined_at', 'is_active',
    )
    readonly_fields = ('joined_at', 'created_at', 'updated_at')
    ordering = ('-joined_at',)
    show_change_link = True

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('organization')


# ============================================================
# ORGANIZATION
# ============================================================
@admin.register(Organization)
class OrganizationAdmin(ModelAdmin):
    list_display = (
        'org_id', 'name', 'org_type', 'county_code', 'status',
        'member_count', 'female_member_count', 'youth_member_count',
        'savings_mobilized', 'loans_issued', 'rating',
    )
    list_filter = (
        'org_type', 'status', 'county_code', 'rating', 'data_source',
    )
    search_fields = (
        'org_id', 'name', 'registration_number', 'ward', 'sub_county',
    )
    readonly_fields = (
        'member_count', 'female_member_count', 'youth_member_count',
        'savings_mobilized', 'loans_issued',
        'created_at', 'updated_at',
    )
    inlines = [LeadershipInline, AffiliationInline]
    list_per_page = 50
    list_select_related = True
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)

    fieldsets = (
        ('Identity', {
            'fields': ('org_id', 'name', 'org_type', 'status'),
        }),
        ('Location', {
            'fields': ('county_code', 'sub_county', 'ward'),
        }),
        ('Registration', {
            'fields': (
                'registration_number', 'registration_date', 'data_source',
            ),
        }),
        ('Contact', {
            'fields': ('phone',),
        }),
        ('Aggregated Membership', {
            'fields': (
                'member_count', 'female_member_count', 'youth_member_count',
            ),
            'description': (
                'Read-only aggregates. These are recomputed by the '
                'BeneficiaryAffiliation signal handlers.'
            ),
        }),
        ('Financials', {
            'fields': ('savings_mobilized', 'loans_issued', 'rating'),
            'description': 'SACCO financial snapshot (read-only except rating).',
        }),
        ('Audit', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


# ============================================================
# LEADERSHIP
# ============================================================
@admin.register(Leadership)
class LeadershipAdmin(ModelAdmin):
    list_display = (
        'organization', 'role', 'full_name', 'fubt',
        'is_active', 'term_start', 'term_end',
    )
    list_filter = ('role', 'is_active')
    search_fields = (
        'organization__name', 'organization__org_id',
        'full_name', 'fubt',
    )
    list_select_related = ('organization',)
    autocomplete_fields = ('organization',)
    readonly_fields = ('created_at', 'updated_at')
    list_per_page = 50
    ordering = ('organization', 'role')
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Assignment', {
            'fields': ('organization', 'role', 'is_active'),
        }),
        ('Person', {
            'fields': ('fubt', 'full_name', 'phone'),
            'description': (
                'FUBT is the canonical beneficiary key. '
                'Full name/phone are optional denormalized fields.'
            ),
        }),
        ('Term', {
            'fields': ('term_start', 'term_end'),
        }),
        ('Audit', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


# ============================================================
# BENEFICIARY AFFILIATION
# ============================================================
@admin.register(BeneficiaryAffiliation)
class BeneficiaryAffiliationAdmin(ModelAdmin):
    list_display = (
        'fubt', 'organization', 'affiliation_type',
        'shares_held', 'is_active', 'joined_at',
    )
    list_filter = (
        'affiliation_type', 'is_active', 'organization__org_type',
    )
    search_fields = (
        'fubt', 'organization__name', 'organization__org_id',
    )
    list_select_related = ('organization',)
    autocomplete_fields = ('organization',)
    readonly_fields = ('created_at', 'updated_at')
    list_per_page = 50
    ordering = ('-joined_at', '-created_at')
    date_hierarchy = 'joined_at'

    fieldsets = (
        ('Membership', {
            'fields': ('organization', 'fubt', 'affiliation_type'),
        }),
        ('Financials', {
            'fields': ('shares_held',),
        }),
        ('Status', {
            'fields': ('joined_at', 'is_active'),
        }),
        ('Audit', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )