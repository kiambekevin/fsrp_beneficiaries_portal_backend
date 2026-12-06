from rest_framework import serializers
from .models import AgtechPartner, EngagementLog, DataProcessingAgreement, APICredential


class DPAStatusSerializer(serializers.ModelSerializer):
    partner_name = serializers.CharField(source='partner.name', read_only=True)

    class Meta:
        model = DataProcessingAgreement
        fields = [
            'partner', 'partner_name', 'signed_date', 'expires_at',
            'document_url', 'is_active',
        ]


class APICredentialSerializer(serializers.ModelSerializer):
    class Meta:
        model = APICredential
        fields = ['key_prefix', 'scopes', 'is_active', 'last_used_at', 'expires_at']
        read_only_fields = ['key_prefix', 'last_used_at']


class PartnerListSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgtechPartner
        fields = [
            'partner_id', 'name', 'focus_area', 'status',
            'pathway', 'county_coverage',
        ]


class PartnerDetailSerializer(serializers.ModelSerializer):
    dpa = DPAStatusSerializer(many=True, read_only=True)
    credentials = APICredentialSerializer(many=True, read_only=True)

    class Meta:
        model = AgtechPartner
        fields = [
            'partner_id', 'name', 'focus_area', 'status', 'pathway',
            'county_coverage', 'contact_email', 'contact_phone',
            'dpa', 'credentials',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['partner_id', 'created_at', 'updated_at']


class EngagementLogSerializer(serializers.ModelSerializer):
    partner_name = serializers.CharField(source='partner.name', read_only=True)

    class Meta:
        model = EngagementLog
        fields = [
            'id', 'partner', 'partner_name', 'fubt', 'event_type',
            'consent_verified', 'payload', 'occurred_at', 'external_reference',
        ]
        read_only_fields = ['id', 'created_at']


class WebhookEventSerializer(serializers.Serializer):
    fubt = serializers.CharField(max_length=64)
    event_type = serializers.ChoiceField(choices=[
        'APMS', 'ADVISORY', 'MARKET', 'FLID', 'OMFP', 'TIMPS',
    ])
    occurred_at = serializers.DateTimeField()
    payload = serializers.JSONField(default=dict)
    reference = serializers.CharField(required=False, allow_blank=True)

    def validate_fubt(self, value):
        if not value.startswith('FSRP-KE-'):
            raise serializers.ValidationError('Invalid FUBT format.')
        return value