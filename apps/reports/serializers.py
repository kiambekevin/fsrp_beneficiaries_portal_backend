from rest_framework import serializers
from .models import ReportJob, ReportTemplate


class ReportJobSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReportJob
        fields = [
            'job_id', 'report_type', 'file_format', 'status',
            'filters', 'requested_by', 'requested_by_role',
            'row_count', 'file_size_bytes',
            'created_at', 'completed_at', 'expires_at',
            'error_message',
        ]
        read_only_fields = fields


class ReportRequestSerializer(serializers.Serializer):
    report_type = serializers.ChoiceField(choices=[
        'BENEFICIARIES', 'INTERVENTIONS', 'COOPERATIVES',
        'ADVISORIES', 'TRACEABILITY',
    ])
    file_format = serializers.ChoiceField(choices=['CSV', 'XLSX', 'PDF'])
    filters = serializers.JSONField(required=False, default=dict)


class ReportTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReportTemplate
        fields = [
            'id', 'name', 'report_type', 'file_format',
            'default_filters', 'schedule_cron',
            'recipients', 'is_active',
        ]
        read_only_fields = ['id']