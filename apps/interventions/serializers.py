# apps/interventions/serializers.py
from rest_framework import serializers
from .models import (
    Program, InterventionType, DeliveryEvent,
    RecommendationReceipt, ReviewFlag,
)

from apps.beneficiaries.models import BeneficiaryProfile
from apps.identity_vault.services import IdentityVaultService
from apps.core.privacy import mask_sensitive_data


class ProgramSerializer(serializers.ModelSerializer):
    class Meta:
        model = Program
        fields = ['code', 'name', 'description', 'start_date', 'end_date', 'is_active']
        read_only_fields = ['code']


class InterventionTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = InterventionType
        fields = [
            'code', 'name', 'owner_app', 'data_source_system',
            'requires_consent', 'is_active',
        ]
        read_only_fields = ['code']


class DeliveryEventSerializer(serializers.ModelSerializer):
    intervention_name = serializers.CharField(source='intervention_type.name', read_only=True)
    program_name = serializers.CharField(source='program.name', read_only=True, allow_null=True)

    # --- Nested Beneficiary Fields ---
    beneficiary_name = serializers.SerializerMethodField()
    beneficiary_gender = serializers.SerializerMethodField()
    beneficiary_value_chain = serializers.SerializerMethodField()

    class Meta:
        model = DeliveryEvent
        fields = [
            'id', 'fubt', 'intervention_type', 'intervention_name',
            'program', 'program_name', 'event_date', 'status',
            'county_code', 'ward',
            'quantity', 'unit', 'batch_number',
            'data_source', 'notes', 'created_at',
            'beneficiary_name', 'beneficiary_gender', 'beneficiary_value_chain'
        ]
        read_only_fields = ['id', 'created_at']

    def get_beneficiary_name(self, obj):
        # --- FIX 3: Defensive check against None / vault failures ---
        try:
            identity = IdentityVaultService.get_identity(obj.fubt)
            if not identity:
                return "Unknown"

            name = identity.get('full_name')
            if name and name != "Unknown":
                # Mask name: "John Doe" -> "J*** D***"
                return " ".join(
                    [part[0] + "*" * (len(part) - 1) for part in name.split(" ") if part]
                )
            return "Unknown"
        except Exception:
            # If vault lookup fails for any reason, don't crash the API
            return "Unknown"

    def get_beneficiary_gender(self, obj):
        # --- FIX 4: Use the annotated field from the view (no extra query) ---
        gender = getattr(obj, 'ben_gender', None)
        if gender:
            return "Female" if gender == 'F' else "Male" if gender == 'M' else gender
        return "|"

    def get_beneficiary_value_chain(self, obj):
        # --- FIX 5: Use the annotated field from the view (no extra query) ---
        value_chain = getattr(obj, 'ben_value_chain', None)
        return value_chain if value_chain else "|"


class DeliveryEventCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliveryEvent
        fields = [
            'fubt', 'intervention_type', 'program', 'event_date',
            'status', 'county_code', 'ward',
            'quantity', 'unit', 'batch_number', 'data_source', 'notes',
        ]

    def validate_fubt(self, value):
        if not value.startswith('FSRP-KE-'):
            raise serializers.ValidationError('Invalid FUBT format.')
        return value

    def validate_quantity(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError('Quantity must be positive.')
        return value


class RecommendationReceiptSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecommendationReceipt
        fields = [
            'id', 'fubt', 'recommendation_type', 'source_system',
            'payload', 'delivered_at', 'delivery_channel', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class ReviewFlagSerializer(serializers.ModelSerializer):
    delivery_event_fubt = serializers.CharField(
        source='delivery_event.fubt', read_only=True
    )

    class Meta:
        model = ReviewFlag
        fields = [
            'id', 'delivery_event', 'delivery_event_fubt', 'reason',
            'flagged_by', 'is_resolved', 'resolution_note',
            'resolved_at', 'created_at',
        ]
        read_only_fields = ['id', 'created_at', 'resolved_at']
