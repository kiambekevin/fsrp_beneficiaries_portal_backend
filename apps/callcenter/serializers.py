from rest_framework import serializers
from .models import CallCenterInteraction, CallbackQueue


class InteractionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CallCenterInteraction
        fields = [
            'interaction_id', 'fubt', 'caller_phone_masked',
            'channel', 'topic', 'agent_id', 'duration_seconds',
            'outcome', 'escalation_flag', 'consent_verified',
            'notes', 'occurred_at',
        ]
        read_only_fields = ['interaction_id', 'caller_phone_masked', 'occurred_at']


class CallLogSerializer(serializers.Serializer):
    fubt = serializers.CharField(required=False, allow_blank=True, max_length=64)
    phone = serializers.CharField(max_length=20)
    channel = serializers.ChoiceField(choices=['INBOUND', 'OUTBOUND'], default='INBOUND')
    topic = serializers.ChoiceField(choices=[
        'ADVISORY', 'PAYMENT', 'REGISTRATION', 'VACCINATION', 'COMPLAINT', 'OTHER',
    ])
    agent_id = serializers.CharField(max_length=50, required=False, default='UNASSIGNED')
    duration = serializers.IntegerField(required=False, default=0, min_value=0)
    outcome = serializers.ChoiceField(
        choices=['RESOLVED', 'ESCALATED', 'CALLBACK', 'UNRESOLVED'],
        default='RESOLVED',
    )
    escalate = serializers.BooleanField(required=False, default=False)
    consent_verified = serializers.BooleanField(required=False, default=False)
    notes = serializers.CharField(required=False, allow_blank=True)


class QueueSerializer(serializers.ModelSerializer):
    interaction_id = serializers.CharField(
        source='interaction.interaction_id', read_only=True
    )
    fubt = serializers.CharField(source='interaction.fubt', read_only=True)

    class Meta:
        model = CallbackQueue
        fields = [
            'id', 'interaction', 'interaction_id', 'fubt',
            'scheduled_at', 'is_completed', 'completed_at',
            'assigned_to', 'notes',
        ]
        read_only_fields = ['id', 'completed_at']