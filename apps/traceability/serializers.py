from rest_framework import serializers
from .models import TraceabilityChain, TraceabilityLink


class LinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = TraceabilityLink
        fields = [
            'id', 'fubt', 'link_type', 'source_app',
            'source_ref', 'target_ref', 'metadata', 'occurred_at',
        ]
        read_only_fields = ['id']


class ChainSerializer(serializers.ModelSerializer):
    class Meta:
        model = TraceabilityChain
        fields = [
            'fubt', 'total_interventions',
            'first_intervention_date', 'last_intervention_date',
            'organizations', 'agtechs', 'last_updated',
        ]
        read_only_fields = fields