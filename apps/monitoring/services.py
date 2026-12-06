from rest_framework import serializers
from .models import MonitoringIndicator, IndicatorSnapshot, DataQualityIssue


class IndicatorSerializer(serializers.ModelSerializer):
    class Meta:
        model = MonitoringIndicator
        fields = [
            'code', 'name', 'category', 'unit',
            'target_value', 'is_active',
        ]
        read_only_fields = ['code']


class SnapshotSerializer(serializers.ModelSerializer):
    indicator_name = serializers.CharField(source='indicator.name', read_only=True)
    indicator_code = serializers.CharField(source='indicator.code', read_only=True)

    class Meta:
        model = IndicatorSnapshot
        fields = [
            'indicator', 'indicator_code', 'indicator_name',
            'snapshot_date', 'county_code', 'value',
            'previous_value', 'trend', 'metadata',
        ]
        read_only_fields = fields


class IssueSerializer(serializers.ModelSerializer):
    class Meta:
        model = DataQualityIssue
        fields = [
            'id', 'issue_type', 'source_app', 'source_ref',
            'severity', 'description', 'is_resolved', 'resolved_at',
        ]
        read_only_fields = ['id', 'resolved_at']