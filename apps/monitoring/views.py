from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from .models import MonitoringIndicator, IndicatorSnapshot, DataQualityIssue
from .serializers import IndicatorSerializer, SnapshotSerializer, IssueSerializer


class IndicatorListView(generics.ListAPIView):
    queryset = MonitoringIndicator.objects.filter(is_active=True)
    serializer_class = IndicatorSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=['Monitoring'],
        summary='List active monitoring indicators',
        parameters=[OpenApiParameter('category', OpenApiTypes.STR, enum=['REACH', 'ADOPTION', 'INCLUSION'])],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class SnapshotListView(generics.ListAPIView):
    serializer_class = SnapshotSerializer
    permission_classes = [IsAuthenticated]
    ordering_fields = ['snapshot_date']

    @extend_schema(
        tags=['Monitoring'],
        summary='List indicator snapshots (time-series)',
        parameters=[
            OpenApiParameter('indicator', OpenApiTypes.STR),
            OpenApiParameter('county', OpenApiTypes.STR),
        ],
    )
    def get_queryset(self):
        qs = IndicatorSnapshot.objects.select_related('indicator')
        code = self.request.query_params.get('indicator')
        if code:
            qs = qs.filter(indicator__code=code)
        county = self.request.query_params.get('county')
        if county:
            qs = qs.filter(county_code=county)
        return qs


class QualityIssueListView(generics.ListAPIView):
    queryset = DataQualityIssue.objects.filter(is_resolved=False)
    serializer_class = IssueSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=['Monitoring'], summary='List unresolved data quality issues')
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)