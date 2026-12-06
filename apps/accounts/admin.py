from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils import timezone
from unfold.admin import ModelAdmin
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from .models import CustomUser, LoginOTP


class LoginOTPInline(admin.TabularInline):
    """Read-only inline showing recent OTPs for auditing."""
    model = LoginOTP
    extra = 0
    max_num = 0
    can_delete = False
    fields = (
        'purpose', 'channel', 'destination', 'is_consumed',
        'attempts', 'expires_at', 'verified_at', 'created_at',
    )
    readonly_fields = fields
    ordering = ('-created_at',)

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(CustomUser)
class CustomUserAdmin(BaseUserAdmin, ModelAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm

    # --- List View ---
    list_display = (
        'email', 'full_name', 'role', 'account_status',
        'is_active', 'is_staff', 'mfa_enabled',
        'county_code', 'created_at',
    )
    list_display_links = ('email', 'full_name')
    list_filter = (
        'account_status', 'role', 'is_active', 'is_staff',
        'mfa_enabled', 'email_verified', 'phone_verified',
        'county_code', 'organization_type', 'registration_source',
    )
    search_fields = (
        'email', 'full_name', 'phone', 'employee_id',
        'county_code', 'organization',
        'phone_hash', 'national_id_hash',
    )
    ordering = ('-created_at',)
    list_per_page = 50
    date_hierarchy = 'created_at'
    filter_horizontal = ('groups', 'user_permissions')

    # --- Read-only fields ---
    readonly_fields = (
        'id', 'last_login', 'last_login_ip', 'last_login_user_agent',
        'created_at', 'updated_at',
        'phone_hash', 'national_id_hash',
        'password_changed_at', 'approved_at', 'deactivated_at',
    )

    # --- Change View Fieldsets ---
    fieldsets = (
        ('Authentication', {
            'fields': ('email', 'password'),
            'description': "Password is typically unused | users log in via OTP.",
        }),
        ('Personal Information', {
            'fields': (
                'full_name', 'phone', 'secondary_phone',
                'national_id', 'employee_id',
            ),
        }),
        ('Role & Scope', {
            'fields': (
                'role', 'requested_role',
                'county_code', 'sub_county_code', 'ward_code',
            ),
        }),
        ('Organization Context', {
            'fields': (
                'organization', 'organization_type',
                'department', 'job_title', 'assigned_supervisor',
            ),
        }),
        ('Account Lifecycle & Approval', {
            'fields': (
                'account_status', 'registration_source',
                'email_verified', 'phone_verified',
                'approved_by', 'approved_at',
                'data_access_expires_at',
                'deactivated_at', 'deactivation_reason',
            ),
            'description': "Set Account Status to 'Active' to allow login via OTP.",
        }),
        ('Django Permissions', {
            'fields': (
                'is_active', 'is_staff', 'is_superuser',
                'groups', 'user_permissions',
            ),
            'classes': ('collapse',),
        }),
        ('Security & Auditing', {
            'fields': (
                'mfa_enabled', 'must_change_password', 'password_changed_at',
                'failed_login_attempts', 'locked_until',
                'last_login', 'last_login_ip', 'last_login_user_agent',
            ),
            'classes': ('collapse',),
        }),
        ('Compliance & Preferences', {
            'fields': (
                'terms_accepted_at', 'privacy_policy_accepted_at',
                'privacy_policy_version',
                'digest_opt_in', 'preferred_language', 'timezone',
            ),
            'classes': ('collapse',),
        }),
        ('System Metadata', {
            'fields': (
                'id', 'created_at', 'updated_at',
                'phone_hash', 'national_id_hash',
            ),
            'classes': ('collapse',),
        }),
    )

    # --- Add View Fieldsets ---
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'email', 'full_name',
                'role', 'county_code',
                'password1', 'password2',
            ),
        }),
    )

    # --- Inlines ---
    inlines = [LoginOTPInline]

    # --- Actions ---
    actions = [
        'approve_users', 'reject_users',
        'lock_users', 'unlock_users',
        'reset_failed_logins',
    ]

    # --- Helpers ---
    def _exclude_self(self, request, queryset):
        """Prevent an admin from applying destructive actions to themselves."""
        if request.user.pk:
            return queryset.exclude(pk=request.user.pk)
        return queryset

    # --- Bulk Actions ---
    @admin.action(description="Approve selected pending users")
    def approve_users(self, request, queryset):
        qs = queryset.filter(account_status=CustomUser.AccountStatus.PENDING)
        updated = qs.update(
            account_status=CustomUser.AccountStatus.ACTIVE,
            approved_by=request.user,
            approved_at=timezone.now(),
            is_active=True,
        )
        self.message_user(
            request,
            f"{updated} user(s) approved and activated "
            f"({queryset.count() - updated} skipped | not pending).",
        )

    @admin.action(description="Reject / deactivate selected users")
    def reject_users(self, request, queryset):
        qs = self._exclude_self(request, queryset)
        updated = qs.update(
            account_status=CustomUser.AccountStatus.DEACTIVATED,
            deactivated_at=timezone.now(),
            deactivation_reason="Rejected by admin via bulk action.",
            is_active=False,
        )
        self.message_user(request, f"{updated} user(s) deactivated.")

    @admin.action(description="Lock selected users (force logout)")
    def lock_users(self, request, queryset):
        qs = self._exclude_self(request, queryset)
        locked_until = timezone.now() + timezone.timedelta(days=36500)
        updated = qs.update(locked_until=locked_until)
        self.message_user(request, f"{updated} user(s) locked out.")

    @admin.action(description="Unlock selected users")
    def unlock_users(self, request, queryset):
        updated = queryset.update(locked_until=None, failed_login_attempts=0)
        self.message_user(request, f"{updated} user(s) unlocked.")

    @admin.action(description="Reset failed login attempts")
    def reset_failed_logins(self, request, queryset):
        updated = queryset.update(failed_login_attempts=0)
        self.message_user(request, f"Reset failed-login counter for {updated} user(s).")

    # --- save_model hook: auto-stamp approval fields ---
    def save_model(self, request, obj, form, change):
        # Auto-stamp approved_by/approved_at when status flips to ACTIVE
        if (
            change
            and 'account_status' in form.changed_data
            and obj.account_status == CustomUser.AccountStatus.ACTIVE
            and not obj.approved_at
        ):
            obj.approved_by = request.user
            obj.approved_at = timezone.now()
            obj.is_active = True

        # Auto-stamp deactivation fields when status flips to DEACTIVATED
        if (
            change
            and 'account_status' in form.changed_data
            and obj.account_status == CustomUser.AccountStatus.DEACTIVATED
            and not obj.deactivated_at
        ):
            obj.deactivated_at = timezone.now()
            obj.is_active = False

        super().save_model(request, obj, form, change)