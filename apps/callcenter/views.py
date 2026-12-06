from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from .models import CallCenterInteraction, CallbackQueue
from .serializers import InteractionSerializer, QueueSerializer, CallLogSerializer
from .services import CallLogService
from apps.core.permissions import IsAnalystOrAbove


class InteractionListView(generics.ListAPIView):
    serializer_class = InteractionSerializer
    permission_classes = [IsAuthenticated]
    ordering_fields = ['occurred_at']

    @extend_schema(
        tags=['Call Center'],
        summary='List call center interactions',
        parameters=[
            OpenApiParameter('topic', OpenApiTypes.STR,
                             enum=['ADVISORY', 'PAYMENT', 'REGISTRATION', 'VACCINATION', 'COMPLAINT', 'OTHER']),
            OpenApiParameter('outcome', OpenApiTypes.STR,
                             enum=['RESOLVED', 'ESCALATED', 'CALLBACK', 'UNRESOLVED']),
        ],
    )
    def get_queryset(self):
        qs = CallCenterInteraction.objects.all()
        topic = self.request.query_params.get('topic')
        if topic:
            qs = qs.filter(topic=topic)
        outcome = self.request.query_params.get('outcome')
        if outcome:
            qs = qs.filter(outcome=outcome)
        return qs


class LogCallWebhookView(APIView):
    authentication_classes = []
    permission_classes = []

    @extend_schema(
        tags=['Call Center'],
        summary='CTI webhook | log a call',
        description='Computer-Telephony Integration webhook. Called by the PBX system on call completion.',
        request=CallLogSerializer,
        responses={201: InteractionSerializer},
    )
    def post(self, request):
        interaction = CallLogService.log_call(request.data)
        return Response(InteractionSerializer(interaction).data, status=status.HTTP_201_CREATED)


class QueueListView(generics.ListAPIView):
    queryset = CallbackQueue.objects.filter(is_completed=False)
    serializer_class = QueueSerializer
    permission_classes = [IsAnalystOrAbove]

    @extend_schema(tags=['Call Center'], summary='List pending callback queue')
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class EscalateCallView(APIView):
    permission_classes = [IsAnalystOrAbove]

    @extend_schema(
        tags=['Call Center'],
        summary='Escalate an interaction to callback queue',
        request={'application/json': {'type': 'object', 'properties': {'assigned_to': {'type': 'string'}}}},
    )
    def post(self, request, interaction_id):
        interaction = CallCenterInteraction.objects.get(interaction_id=interaction_id)
        assigned = request.data.get('assigned_to', 'UNASSIGNED')
        CallLogService.escalate_to_queue(interaction, assigned)
        return Response({'status': 'escalated', 'assigned_to': assigned})