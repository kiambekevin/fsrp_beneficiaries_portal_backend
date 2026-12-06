from rest_framework import generics
from rest_framework.permissions import IsAuthenticated, AllowAny
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from .models import DashboardSnapshot, MapAggregation
from .serializers import SnapshotSerializer, MapAggregationSerializer


class SnapshotListView(generics.ListAPIView):
    """
    Public list of dashboard snapshots. Exposes only aggregated, non-PII
    metrics (national KPIs, county KPIs, trends) — safe for public consumption.
    """
    serializer_class = SnapshotSerializer
    permission_classes = [AllowAny]

    @extend_schema(
        tags=['Analytics'],
        summary='List dashboard snapshots (public)',
        parameters=[
            OpenApiParameter('type', OpenApiTypes.STR,
                             enum=['NATIONAL_KPI', 'COUNTY_KPI', 'INTERVENTION_KPI', 'COOPERATIVE_KPI', 'TREND']),
            OpenApiParameter('county', OpenApiTypes.STR),
        ],
    )
    def get_queryset(self):
        qs = DashboardSnapshot.objects.all().order_by('-computed_at')
        stype = self.request.query_params.get('type')
        if stype:
            qs = qs.filter(snapshot_type=stype)
        county = self.request.query_params.get('county')
        if county:
            qs = qs.filter(county_code=county)
        return qs


class SnapshotDetailView(generics.RetrieveAPIView):
    serializer_class = SnapshotSerializer
    permission_classes = [IsAuthenticated]   # ← stays protected
    lookup_field = 'snapshot_type'

    @extend_schema(
        tags=['Analytics'],
        summary='Get a single dashboard snapshot',
        parameters=[OpenApiParameter('county', OpenApiTypes.STR)],
    )
    def get_object(self):
        stype = self.kwargs['snapshot_type']
        county = self.request.query_params.get('county', '')
        return DashboardSnapshot.objects.get(snapshot_type=stype, county_code=county)


class MapDataView(generics.ListAPIView):
    """
    Public k-anonymized map aggregation. Small cohorts are pre-suppressed
    at the database layer (is_suppressed=True is excluded), so this endpoint
    can safely be consumed by guests without leaking small-group membership.
    """
    serializer_class = MapAggregationSerializer
    permission_classes = [AllowAny]

    @extend_schema(
        tags=['Analytics'],
        summary='Get map aggregation data (k-anonymized, public)',
        description='Returns ward-level counts with small cohorts suppressed (<5).',
        parameters=[OpenApiParameter('county', OpenApiTypes.STR)],
    )
    def get_queryset(self):
        qs = MapAggregation.objects.filter(is_suppressed=False)
        county = self.request.query_params.get('county')
        if county:
            qs = qs.filter(county_code=county)
        return qs


class TrendView(generics.RetrieveAPIView):
    """Convenience endpoint returning just the trend array."""
    permission_classes = [IsAuthenticated]   # ← stays protected
    serializer_class = SnapshotSerializer

    @extend_schema(tags=['Analytics'], summary='Get monthly trend data')
    def get(self, request):
        from rest_framework.response import Response
        try:
            snapshot = DashboardSnapshot.objects.get(snapshot_type='TREND', county_code='')
            return Response(snapshot.payload)
        except DashboardSnapshot.DoesNotExist:
            return Response({'trend': []})