from rest_framework import serializers
from .models import ConsentRecord, DataSubjectRequest, PrivacyNoticeVersion


class PrivacyNoticeSerializer(serializers.ModelSerializer):
    class Meta:
        model = PrivacyNoticeVersion
        fields = ['version', 'content_hash', 'effective_from', 'is_current']


class ConsentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConsentRecord
        fields = [
            'id', 'fubt', 'purpose', 'channel', 'consent_version',
            'is_granted', 'granted_at', 'withdrawn_at',
        ]
        read_only_fields = ['id', 'granted_at', 'withdrawn_at']

    def validate_fubt(self, value):
        if not value.startswith('FSRP-KE-'):
            raise serializers.ValidationError('Invalid FUBT format.')
        return value


class DSRSerializer(serializers.ModelSerializer):
    class Meta:
        model = DataSubjectRequest
        fields = [
            'request_id', 'fubt', 'request_type', 'status',
            'description', 'submitted_at', 'sla_deadline',
            'resolved_at', 'resolution_notes',
        ]
        read_only_fields = [
            'request_id', 'status', 'submitted_at',
            'sla_deadline', 'resolved_at',
        ]

    def create(self, validated_data):
        import uuid
        from django.utils import timezone
        from datetime import timedelta
        validated_data['request_id'] = f"DSR-{uuid.uuid4().hex[:8].upper()}"
        validated_data['sla_deadline'] = timezone.now() + timedelta(days=30)
        return super().create(validated_data)


class DSRAcknowledgeSerializer(serializers.Serializer):
    request_id = serializers.CharField()
    status = serializers.CharField()
    sla_deadline = serializers.DateTimeField()
    message = serializers.CharField()