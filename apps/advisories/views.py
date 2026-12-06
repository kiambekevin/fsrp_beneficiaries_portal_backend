from rest_framework import generics, viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from .models import AdvisoryCampaign, DeliveryReceipt, DigitalEngagementMetric
from .serializers import (
    CampaignSerializer,
    ReceiptSerializer,
    DispatchSerializer,
    MetricSerializer,
)
from .services import AdvisoryDispatcher
from apps.core.permissions import IsAnalystOrAbove


class CampaignViewSet(viewsets.ModelViewSet):
    queryset = AdvisoryCampaign.objects.all()
    serializer_class = CampaignSerializer
    permission_classes = [IsAnalystOrAbove]

    @extend_schema(tags=['Advisories'], summary='Manage advisory campaigns')
    def get_queryset(self):
        qs = super().get_queryset()
        status_filter = self.request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs


class CampaignDispatchView(APIView):
    permission_classes = [IsAnalystOrAbove]

    @extend_schema(
        tags=['Advisories'],
        summary='Dispatch a campaign to recipients',
        description='Queues the campaign for delivery via SMS/USSD. Enforces consent.',
        request=DispatchSerializer,
        responses={202: OpenApiTypes.OBJECT},
    )
    def post(self, request, campaign_id):
        serializer = DispatchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        AdvisoryDispatcher.dispatch_campaign(campaign_id, serializer.validated_data['recipients'])
        return Response({'status': 'dispatched', 'campaign_id': campaign_id}, status=status.HTTP_202_ACCEPTED)


class DeliveryReceiptListView(generics.ListAPIView):
    serializer_class = ReceiptSerializer
    permission_classes = [IsAuthenticated]
    ordering_fields = ['sent_at']

    @extend_schema(
        tags=['Advisories'],
        summary='List delivery receipts',
        parameters=[
            OpenApiParameter('campaign', OpenApiTypes.STR),
            OpenApiParameter('status', OpenApiTypes.STR, enum=['SENT', 'DELIVERED', 'FAILED', 'OPTED_OUT']),
        ],
    )
    def get_queryset(self):
        qs = DeliveryReceipt.objects.select_related('campaign')
        campaign_id = self.request.query_params.get('campaign')
        if campaign_id:
            qs = qs.filter(campaign__campaign_id=campaign_id)
        st = self.request.query_params.get('status')
        if st:
            qs = qs.filter(status=st)
        return qs


class EngagementMetricListView(generics.ListAPIView):
    serializer_class = MetricSerializer
    permission_classes = [IsAuthenticated]
    ordering_fields = ['date']

    @extend_schema(
        tags=['Advisories'],
        summary='Digital engagement metrics per county',
        parameters=[OpenApiParameter('county', OpenApiTypes.STR)],
    )
    def get_queryset(self):
        qs = DigitalEngagementMetric.objects.all()
        county = self.request.query_params.get('county')
        if county:
            qs = qs.filter(county_code=county)
        return qs