from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from .models import AgtechPartner, EngagementLog, DataProcessingAgreement
from .serializers import (
    PartnerListSerializer,
    PartnerDetailSerializer,
    EngagementLogSerializer,
    WebhookEventSerializer,
    DPAStatusSerializer,
)
from .services import WebhookIngestionService


class PartnerListView(generics.ListAPIView):
    queryset = AgtechPartner.objects.filter(status='LIVE')
    serializer_class = PartnerListSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ['name', 'focus_area']
    ordering_fields = ['name', 'created_at']

    @extend_schema(
        tags=['Agtechs'],
        summary='List active agtech partners',
        parameters=[
            OpenApiParameter('pathway', OpenApiTypes.STR, enum=['1', '2']),
            OpenApiParameter('focus_area', OpenApiTypes.STR),
        ],
    )
    def get_queryset(self):
        qs = super().get_queryset()
        pathway = self.request.query_params.get('pathway')
        if pathway:
            qs = qs.filter(pathway=pathway)
        focus = self.request.query_params.get('focus_area')
        if focus:
            qs = qs.filter(focus_area__icontains=focus)
        return qs


class PartnerDetailView(generics.RetrieveAPIView):
    serializer_class = PartnerDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'partner_id'
    queryset = AgtechPartner.objects.prefetch_related('dpa', 'credentials')

    @extend_schema(tags=['Agtechs'], summary='Get agtech partner detail')
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class EngagementLogListView(generics.ListAPIView):
    serializer_class = EngagementLogSerializer
    permission_classes = [IsAuthenticated]
    ordering_fields = ['occurred_at']

    @extend_schema(
        tags=['Agtechs'],
        summary='List agtech engagement logs',
        parameters=[
            OpenApiParameter('partner', OpenApiTypes.STR),
            OpenApiParameter('event_type', OpenApiTypes.STR,
                             enum=['APMS', 'ADVISORY', 'MARKET', 'FLID', 'OMFP', 'TIMPS']),
        ],
    )
    def get_queryset(self):
        qs = EngagementLog.objects.select_related('partner')
        partner = self.request.query_params.get('partner')
        if partner:
            qs = qs.filter(partner__partner_id=partner)
        etype = self.request.query_params.get('event_type')
        if etype:
            qs = qs.filter(event_type=etype)
        return qs


class WebhookIngestionView(APIView):
    authentication_classes = []
    permission_classes = []

    @extend_schema(
        tags=['Agtechs'],
        summary='Agtech webhook ingestion endpoint',
        description='Ingests a webhook event. Enforces consent before storing. API key authentication is handled by custom middleware.',
        request=WebhookEventSerializer,
        responses={201: OpenApiTypes.OBJECT, 403: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT},
    )
    def post(self, request, partner_id):
        serializer = WebhookEventSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            log = WebhookIngestionService.ingest_event(partner_id, serializer.validated_data)
            return Response({'status': 'received', 'log_id': str(log.id)}, status=status.HTTP_201_CREATED)
        except PermissionError as e:
            return Response({'error': str(e)}, status=status.HTTP_403_FORBIDDEN)
        except AgtechPartner.DoesNotExist:
            return Response({'error': 'Unknown partner'}, status=status.HTTP_404_NOT_FOUND)


class DPAStatusView(generics.ListAPIView):
    serializer_class = DPAStatusSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=['Agtechs'], summary='List Data Processing Agreements status')
    def get_queryset(self):
        return DataProcessingAgreement.objects.filter(is_active=True).select_related('partner')