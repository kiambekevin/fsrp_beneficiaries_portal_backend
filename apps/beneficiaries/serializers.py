from rest_framework import serializers
from .models import BeneficiaryProfile
from apps.identity_vault.services import IdentityVaultService
from apps.core.privacy import mask_sensitive_data
import logging

logger = logging.getLogger(__name__)

class BeneficiaryListSerializer(serializers.ModelSerializer):
    class Meta:
        model = BeneficiaryProfile
        fields = [
            'fubt', 'county_code', 'ward', 'gender', 'age_cohort',
            'primary_value_chain', 'kiamis_status',
        ]


class BeneficiaryDetailSerializer(serializers.ModelSerializer):
    # Override the fields that come from the vault
    full_name = serializers.SerializerMethodField()
    national_id = serializers.SerializerMethodField()
    phone = serializers.SerializerMethodField()

    class Meta:
        model = BeneficiaryProfile
        fields = '__all__'  # This now includes the 3 custom fields above
        read_only_fields = ['fubt', 'created_at', 'updated_at']

    def _get_identity_data(self, obj):
        """Helper to fetch identity from the vault and cache it per instance."""
        if not hasattr(obj, '_cached_identity'):
            try:
                obj._cached_identity = IdentityVaultService.get_identity(obj.fubt)
            except Exception as e:
                logger.error(f"Vault lookup failed for FUBT {obj.fubt}: {e}")
                obj._cached_identity = None
        return obj._cached_identity

    def get_full_name(self, obj):
        identity = self._get_identity_data(obj)
        if not identity or not identity.get('full_name'):
            return "Unknown"

        name = identity['full_name']
        request = self.context.get('request')

        # Roles authorized to see the full unmasked name
        unmasked_roles = [
            'DPO', 
            'NATIONAL_OFFICER', 
            'COUNTY_OFFICER', 
            'DATA_STEWARD', 
            'ADMIN'
        ]
        
        if request and hasattr(request, 'user') and request.user.role in unmasked_roles:
            return name
            
        # Mask the name for other roles: "John Doe" -> "J*** D***"
        return " ".join([part[0] + "*" * (len(part) - 1) for part in name.split(" ") if part])

    def get_national_id(self, obj):
        identity = self._get_identity_data(obj)
        if not identity or not identity.get('national_id'):
            return "Encrypted"
            
        # Mask for ALL roles
        return mask_sensitive_data(identity['national_id'])

    def get_phone(self, obj):
        identity = self._get_identity_data(obj)
        if not identity or not identity.get('phone'):
            return "Encrypted"
            
        # Mask for ALL roles
        return mask_sensitive_data(identity['phone'])


class BeneficiaryRegistrationSerializer(serializers.Serializer):
    # --- Identity (goes to vault) ---
    national_id = serializers.CharField(max_length=20, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    full_name = serializers.CharField(max_length=200)
    county_code = serializers.CharField(max_length=10)
    dob = serializers.DateField(required=False, allow_null=True)

    # --- Profile ---
    ward = serializers.CharField(max_length=100, required=False, allow_blank=True)
    gender = serializers.ChoiceField(choices=['M', 'F', 'O'], required=False, default='O')
    age_cohort = serializers.ChoiceField(
        choices=['YOUTH', 'ADULT', 'SENIOR'], required=False, default='ADULT'
    )
    value_chain = serializers.CharField(max_length=50, required=False, allow_blank=True)
    kiamis_status = serializers.ChoiceField(
        choices=['PENDING', 'VERIFIED', 'REJECTED'], required=False, default='VERIFIED'
    )

    # --- Optional: Link an intervention at the same time ---
    intervention_code = serializers.CharField(max_length=50, required=False, allow_blank=True)
    quantity = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, allow_null=True)
    unit = serializers.CharField(max_length=20, required=False, allow_blank=True)
    batch_number = serializers.CharField(max_length=100, required=False, allow_blank=True)
    event_date = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        if not any([attrs.get('national_id'), attrs.get('phone')]):
            raise serializers.ValidationError(
                'At least one of national_id or phone is required.'
            )
        return attrs
