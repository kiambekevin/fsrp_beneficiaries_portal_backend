from rest_framework import serializers
from .models import AdvisoryCampaign, DeliveryReceipt, DigitalEngagementMetric


class CampaignSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdvisoryCampaign
        fields = [
            'campaign_id', 'title', 'body', 'advisory_type', 'severity',
            'channels', 'target_counties', 'source_system', 'status',
            'scheduled_at', 'sent_at',
        ]
        read_only_fields = ['campaign_id', 'sent_at', 'status']

    def validate_channels(self, value):
        valid = {'SMS', 'USSD', 'VOICE', 'APP'}
        if not set(value).issubset(valid):
            raise serializers.ValidationError(f'Channels must be a subset of {valid}')
        return value

    def validate_target_counties(self, value):
        if not value:
            raise serializers.ValidationError('At least one county is required.')
        return value


class DispatchSerializer(serializers.Serializer):
    recipients = serializers.ListField(
        child=serializers.DictField(),
        help_text="List of dicts with 'fubt', 'phone', 'opted_in' keys",
    )

    def validate_recipients(self, value):
        for r in value:
            if 'fubt' not in r or 'phone' not in r:
                raise serializers.ValidationError(
                    'Each recipient must have fubt and phone.'
                )
        return value


class ReceiptSerializer(serializers.ModelSerializer):
    campaign_title = serializers.CharField(source='campaign.title', read_only=True)

    class Meta:
        model = DeliveryReceipt
        fields = [
            'campaign', 'campaign_title', 'fubt', 'channel',
            'phone_masked', 'status', 'sent_at', 'delivered_at',
        ]
        read_only_fields = ['phone_masked', 'sent_at', 'delivered_at']


class MetricSerializer(serializers.ModelSerializer):
    class Meta:
        model = DigitalEngagementMetric
        fields = [
            'date', 'county_code', 'advisories_sent',
            'delivered', 'failed', 'opted_out',
        ]