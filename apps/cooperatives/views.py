# apps/cooperatives/views.py
from rest_framework import generics, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Count
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes

from .models import Organization, Leadership, BeneficiaryAffiliation
from .serializers import (
    OrganizationListSerializer,
    OrganizationDetailSerializer,
    LeadershipSerializer,
    AffiliationSerializer,
)
from apps.core.permissions import IsAnalystOrAbove


class OrganizationListView(generics.ListAPIView):
    """
    Returns a paginated list of SACCOs and FPOs.
    Used by the CooperativesPage directory table.
    """
    serializer_class = OrganizationListSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ['name', 'org_id', 'ward']
    ordering_fields = ['member_count', 'name', 'created_at']

    @extend_schema(
        tags=['Cooperatives'],
        summary='List cooperatives',
        parameters=[
            OpenApiParameter('type', OpenApiTypes.STR, enum=['SACCO', 'FPO', 'CIG', 'VMG', 'AGRI_HUB']),
            OpenApiParameter('county', OpenApiTypes.STR),
            OpenApiParameter('status', OpenApiTypes.STR, enum=['ACTIVE', 'PENDING', 'INACTIVE']),
        ],
    )
    def get_queryset(self):
        qs = Organization.objects.all()
        
        org_type = self.request.query_params.get('type')
        if org_type:
            qs = qs.filter(org_type=org_type)
            
        county = self.request.query_params.get('county')
        if county:
            qs = qs.filter(county_code=county)
            
        status_filter = self.request.query_params.get('status')
        if status_filter:
            # Frontend sends "Active", "Pending" - convert to uppercase to match DB
            qs = qs.filter(status=status_filter.upper())
            
        # Role-based scoping
        if self.request.user.role == 'COUNTY_OFFICER' and self.request.user.county_code:
            qs = qs.filter(county_code=self.request.user.county_code)
            
        return qs


class OrganizationDetailView(generics.RetrieveAPIView):
    """
    Returns the full detail of a single cooperative (with leadership).
    Used by the Right-Side Drawer in CooperativesPage.
    """
    serializer_class = OrganizationDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'org_id'
    queryset = Organization.objects.prefetch_related('leadership', 'affiliations')

    @extend_schema(tags=['Cooperatives'], summary='Get cooperative detail')
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class LeadershipListView(generics.ListAPIView):
    serializer_class = LeadershipSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=['Cooperatives'], summary='List cooperative leadership')
    def get_queryset(self):
        org_id = self.request.query_params.get('org_id')
        qs = Leadership.objects.filter(is_active=True)
        if org_id:
            qs = qs.filter(organization__org_id=org_id)
        return qs


class AffiliationViewSet(viewsets.ModelViewSet):
    queryset = BeneficiaryAffiliation.objects.select_related('organization')
    serializer_class = AffiliationSerializer
    permission_classes = [IsAnalystOrAbove]

    @extend_schema(tags=['Cooperatives'], summary='Manage cooperative affiliations')
    def get_queryset(self):
        qs = super().get_queryset()
        org_id = self.request.query_params.get('org_id')
        if org_id:
            qs = qs.filter(organization__org_id=org_id)
        return qs


class OrganizationMapView(APIView):
    """
    Returns the aggregate count of cooperatives per county.
    Used by the KenyaMap component.
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=['Cooperatives'], summary='Get cooperative distribution by county')
    def get(self, request):
        counties = (
            Organization.objects
            .values('county_code')
            .annotate(count=Count('id'))
        )
        data = [
            {'county_code': c['county_code'], 'count': c['count']} 
            for c in counties if c['county_code']
        ]
        return Response(data)