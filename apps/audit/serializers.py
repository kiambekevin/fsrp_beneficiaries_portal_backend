from rest_framework import serializers
from .models import AccessAuditLog, IncidentLog, RetentionPolicy


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccessAuditLog
        fields = [
            'id', 'actor_email', 'actor_role', 'action',
            'resource_type', 'resource_id', 'sensitivity', 'reason',
            'ip_address', 'request_path', 'request_method',
            'response_status', 'metadata', 'occurred_at',
        ]
        read_only_fields = fields


class IncidentSerializer(serializers.ModelSerializer):
    class Meta:
        model = IncidentLog
        fields = [
            'incident_id', 'title', 'description', 'severity', 'status',
            'detected_at', 'contained_at', 'reported_to_odpc_at',
            'affected_fubts', 'root_cause', 'remediation', 'handled_by',
        ]
        read_only_fields = ['incident_id', 'detected_at']

    def validate_affected_fubts(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('affected_fubts must be a list.')
        return value


class RetentionPolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = RetentionPolicy
        fields = [
            'id', 'data_category', 'retention_days',
            'description', 'is_active',
        ]
        read_only_fields = ['id']