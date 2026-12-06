from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import EncryptedIdentityRecord, TokenMapping

@admin.register(EncryptedIdentityRecord)
class EncryptedIdentityRecordAdmin(ModelAdmin):
    list_display = ('fubt', 'encryption_key_version', 'is_redacted', 'created_at')
    list_filter = ('is_redacted', 'encryption_key_version')
    search_fields = ('fubt',)
    readonly_fields = ('fubt', 'encrypted_national_id', 'encrypted_phone', 
                       'encrypted_full_name', 'encrypted_dob', 'encrypted_gps_coords',
                       'created_at', 'updated_at')

    def has_add_permission(self, request):
        return False  # Only created via IdentityVaultService

    def has_change_permission(self, request, obj=None):
        return False  # Immutable | use redact service

    def has_delete_permission(self, request, obj=None):
        return False  # Soft-delete only via DPA service


@admin.register(TokenMapping)
class TokenMappingAdmin(ModelAdmin):
    list_display = ('fubt', 'id_type', 'is_primary', 'created_at')
    list_filter = ('id_type', 'is_primary')
    search_fields = ('fubt', 'id_hash')
    readonly_fields = ('id_hash', 'created_at')

    def has_add_permission(self, request):
        return False