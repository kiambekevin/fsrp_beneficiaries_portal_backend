from rest_framework import generics, viewsets, filters
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Subquery, OuterRef
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes

from .models import (
    Program, InterventionType, DeliveryEvent, RecommendationReceipt, ReviewFlag
)
from .serializers import (
    ProgramSerializer,
    InterventionTypeSerializer,
    DeliveryEventSerializer,
    DeliveryEventCreateSerializer,
    RecommendationReceiptSerializer,
    ReviewFlagSerializer,
)
from .filters import DeliveryEventFilter
from .services import AnomalyDetector
from .tasks import scan_delivery_anomalies
from apps.core.permissions import IsAnalystOrAbove
from apps.beneficiaries.models import BeneficiaryProfile


class InterventionTypeListView(generics.ListAPIView):
    queryset = InterventionType.objects.filter(is_active=True)
    serializer_class = InterventionTypeSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=['Interventions'], summary='List all intervention types (13 FSRP interventions)')
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class ProgramViewSet(viewsets.ModelViewSet):
    queryset = Program.objects.all()
    serializer_class = ProgramSerializer
    permission_classes = [IsAnalystOrAbove]

    @extend_schema(tags=['Interventions'], summary='Manage FSRP programs')
    def get_queryset(self):
        return super().get_queryset()


class DeliveryEventListView(generics.ListAPIView):
    serializer_class = DeliveryEventSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = DeliveryEventFilter

    # --- FIX 1: Added filter_backends so search & ordering work ---
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['fubt', 'batch_number']
    ordering_fields = ['event_date', 'created_at']

    @extend_schema(
        tags=['Interventions'],
        summary='List delivery events',
        description='Returns intervention delivery events. County officers see only their county.',
        parameters=[
            OpenApiParameter('intervention', OpenApiTypes.STR),
            OpenApiParameter('county', OpenApiTypes.STR),
            OpenApiParameter('date_from', OpenApiTypes.DATE),
            OpenApiParameter('date_to', OpenApiTypes.DATE),
            OpenApiParameter('status', OpenApiTypes.STR, enum=['PENDING', 'DELIVERED', 'VERIFIED', 'REJECTED']),
        ],
    )
    def get_queryset(self):
        # --- FIX 2: Annotate beneficiary data to eliminate N+1 queries ---
        qs = DeliveryEvent.objects.select_related('intervention_type', 'program')

        profile_subquery = BeneficiaryProfile.objects.filter(fubt=OuterRef('fubt'))
        qs = qs.annotate(
            ben_gender=Subquery(profile_subquery.values('gender')[:1]),
            ben_value_chain=Subquery(profile_subquery.values('primary_value_chain')[:1])
        )

        if self.request.user.role == 'COUNTY_OFFICER' and self.request.user.county_code:
            qs = qs.filter(county_code=self.request.user.county_code)
        return qs


class DeliveryEventCreateView(generics.CreateAPIView):
    serializer_class = DeliveryEventCreateSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=['Interventions'],
        summary='Record a new delivery event',
        description='Creates a delivery event and triggers anomaly detection asynchronously.',
    )
    def perform_create(self, serializer):
        event = serializer.save()
        scan_delivery_anomalies.delay(str(event.id))


class DeliveryEventDetailView(generics.RetrieveAPIView):
    serializer_class = DeliveryEventSerializer
    permission_classes = [IsAuthenticated]
    queryset = DeliveryEvent.objects.select_related('intervention_type', 'program')

    @extend_schema(tags=['Interventions'], summary='Get delivery event detail')
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class RecommendationReceiptListView(generics.ListAPIView):
    serializer_class = RecommendationReceiptSerializer
    permission_classes = [IsAuthenticated]
    ordering_fields = ['delivered_at']

    @extend_schema(
        tags=['Interventions'],
        summary='List recommendation receipts (KALRO/DCAS)',
        parameters=[OpenApiParameter('fubt', OpenApiTypes.STR)],
    )
    def get_queryset(self):
        qs = RecommendationReceipt.objects.all()
        fubt = self.request.query_params.get('fubt')
        if fubt:
            qs = qs.filter(fubt=fubt)
        return qs


class ReviewFlagListView(generics.ListAPIView):
    serializer_class = ReviewFlagSerializer
    permission_classes = [IsAnalystOrAbove]

    @extend_schema(tags=['Interventions'], summary='List unresolved review flags')
    def get_queryset(self):
        return ReviewFlag.objects.filter(is_resolved=False).select_related('delivery_event')


class ReviewFlagResolveView(APIView):
    permission_classes = [IsAnalystOrAbove]

    @extend_schema(
        tags=['Interventions'],
        summary='Resolve a review flag',
        request={'application/json': {'type': 'object', 'properties': {'resolution_note': {'type': 'string'}}}},
    )
    def post(self, request, pk):
        from django.utils import timezone
        flag = ReviewFlag.objects.get(pk=pk)
        flag.is_resolved = True
        flag.resolved_at = timezone.now()
        flag.resolution_note = request.data.get('resolution_note', '')
        flag.save()
        return Response(ReviewFlagSerializer(flag).data)
