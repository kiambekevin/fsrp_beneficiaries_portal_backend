from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from .models import AccessAuditLog, IncidentLog, RetentionPolicy
from .serializers import (
    AuditLogSerializer,
    IncidentSerializer,
    RetentionPolicySerializer,
)
from apps.core.permissions import IsAuditor, IsDataProtectionOfficer


class AuditLogListView(generics.ListAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, IsAuditor | IsDataProtectionOfficer]
    ordering_fields = ['occurred_at']

    @extend_schema(
        tags=['Audit'],
        summary='List access audit logs (Auditor/DPO only)',
        parameters=[
            OpenApiParameter('actor', OpenApiTypes.STR),
            OpenApiParameter('resource', OpenApiTypes.STR),
            OpenApiParameter('sensitivity', OpenApiTypes.STR, enum=['LOW', 'MEDIUM', 'HIGH', 'CRITICAL']),
            OpenApiParameter('action', OpenApiTypes.STR,
                             enum=['VIEW', 'CREATE', 'UPDATE', 'DELETE', 'EXPORT', 'REDACT', 'LOGIN', 'LOGOUT']),
        ],
    )
    def get_queryset(self):
        qs = AccessAuditLog.objects.all()
        actor = self.request.query_params.get('actor')
        if actor:
            qs = qs.filter(actor_email=actor)
        resource = self.request.query_params.get('resource')
        if resource:
            qs = qs.filter(resource_type=resource)
        sens = self.request.query_params.get('sensitivity')
        if sens:
            qs = qs.filter(sensitivity=sens)
        action = self.request.query_params.get('action')
        if action:
            qs = qs.filter(action=action)
        return qs


class AuditLogDetailView(generics.RetrieveAPIView):
    queryset = AccessAuditLog.objects.all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, IsAuditor | IsDataProtectionOfficer]

    @extend_schema(tags=['Audit'], summary='Get single audit log entry')
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class IncidentListView(generics.ListCreateAPIView):
    queryset = IncidentLog.objects.all()
    serializer_class = IncidentSerializer
    permission_classes = [IsAuthenticated, IsDataProtectionOfficer]

    @extend_schema(tags=['Audit'], summary='List or report data incidents')
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(
        tags=['Audit'],
        summary='Report a data breach incident',
        description='Creates a new incident log. DPA 2019 requires ODPC notification within 72 hours.',
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class IncidentDetailView(generics.RetrieveUpdateAPIView):
    queryset = IncidentLog.objects.all()
    serializer_class = IncidentSerializer
    permission_classes = [IsAuthenticated, IsDataProtectionOfficer]
    lookup_field = 'incident_id'

    @extend_schema(tags=['Audit'], summary='Get or update an incident')
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(tags=['Audit'], summary='Update incident (status, remediation)')
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)


class RetentionPolicyListView(generics.ListAPIView):
    queryset = RetentionPolicy.objects.filter(is_active=True)
    serializer_class = RetentionPolicySerializer
    permission_classes = [IsAuthenticated, IsDataProtectionOfficer]

    @extend_schema(tags=['Audit'], summary='List active retention policies')
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)