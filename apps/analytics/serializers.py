from rest_framework import serializers
from .models import DashboardSnapshot, MapAggregation


class SnapshotSerializer(serializers.ModelSerializer):
    class Meta:
        model = DashboardSnapshot
        fields = [
            'snapshot_type', 'county_code', 'payload',
            'computed_at', 'valid_until',
        ]
        read_only_fields = fields


class MapAggregationSerializer(serializers.ModelSerializer):
    class Meta:
        model = MapAggregation
        fields = [
            'county_code', 'ward', 'grid_cell_id',
            'beneficiary_count', 'service_reached_count',
            'is_suppressed',
        ]
        read_only_fields = fields