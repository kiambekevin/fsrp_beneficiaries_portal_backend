from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from drf_spectacular.utils import extend_schema, OpenApiExample
from drf_spectacular.types import OpenApiTypes
from .models import ConsentRecord, DataSubjectRequest, PrivacyNoticeVersion
from .serializers import (
    ConsentSerializer,
    DSRSerializer,
    DSRAcknowledgeSerializer,
    PrivacyNoticeSerializer,
)
from .services import USSDHandler, ConsentEngine


class PrivacyNoticeListView(generics.ListAPIView):
    queryset = PrivacyNoticeVersion.objects.order_by('-effective_from')
    serializer_class = PrivacyNoticeSerializer
    permission_classes = [AllowAny]

    @extend_schema(tags=['Consent & Rights'], summary='List privacy notice versions')
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class ConsentCreateView(generics.CreateAPIView):
    queryset = ConsentRecord.objects.all()
    serializer_class = ConsentSerializer
    permission_classes = [AllowAny]

    @extend_schema(
        tags=['Consent & Rights'],
        summary='Record a consent decision',
        description='Captures a beneficiary consent (grant or withdraw) for a specific purpose.',
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class ConsentStatusView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=['Consent & Rights'],
        summary='Check consent status for a purpose',
        parameters=[
            OpenApiTypes.STR,
            OpenApiTypes.STR,
        ],
    )
    def get(self, request, fubt, purpose):
        has_consent = ConsentEngine.has_consent(fubt, purpose)
        return Response({'fubt': fubt, 'purpose': purpose, 'is_granted': has_consent})


class ConsentWithdrawView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=['Consent & Rights'],
        summary='Withdraw consent',
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request, fubt, purpose):
        ConsentEngine.withdraw_consent(fubt, purpose)
        return Response({'status': 'withdrawn', 'fubt': fubt, 'purpose': purpose})


class DSRCreateView(generics.CreateAPIView):
    queryset = DataSubjectRequest.objects.all()
    serializer_class = DSRSerializer
    permission_classes = [AllowAny]

    @extend_schema(
        tags=['Consent & Rights'],
        summary='Submit a Data Subject Request (DPA 2019)',
        description='Creates an Access/Rectify/Erase/Object/Portability request with 30-day SLA.',
        responses={201: DSRAcknowledgeSerializer},
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class DSRListView(generics.ListAPIView):
    queryset = DataSubjectRequest.objects.all()
    serializer_class = DSRSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ['request_id', 'fubt']
    ordering_fields = ['submitted_at', 'sla_deadline']

    @extend_schema(tags=['Consent & Rights'], summary='List Data Subject Requests')
    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.role == 'COUNTY_OFFICER':
            qs = qs.filter(fubt__startswith=f'FSRP-KE-{self.request.user.county_code[:3]}')
        return qs


class USSDWebhookView(APIView):
    authentication_classes = []
    permission_classes = []

    @extend_schema(
        tags=['Consent & Rights'],
        summary='USSD gateway webhook',
        description='Handles USSD sessions from Africa\'s Talking / similar gateway.',
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request):
        session_id = request.data.get('sessionId', '')
        phone = request.data.get('phoneNumber', '')
        text = request.data.get('text', '')

        # In production: lookup FUBT from phone via identity_vault
        fubt = 'FSRP-KE-NRB-DEMO000'
        response_text = USSDHandler.process_input(fubt, text)
        return Response({'response': response_text, 'sessionId': session_id})