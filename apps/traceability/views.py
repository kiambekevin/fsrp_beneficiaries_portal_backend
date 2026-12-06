from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from .models import TraceabilityChain, TraceabilityLink
from .serializers import ChainSerializer, LinkSerializer
from .services import TraceabilityService


class TimelineView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=['Traceability'],
        summary='Get full traceability timeline for a beneficiary',
        description='Returns chronological list of all links (deliveries, engagements, memberships) for a FUBT.',
        responses={200: LinkSerializer(many=True)},
    )
    def get(self, request, fubt):
        timeline = TraceabilityService.get_full_timeline(fubt)
        return Response(timeline)


class ChainDetailView(generics.RetrieveAPIView):
    serializer_class = ChainSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'fubt'
    queryset = TraceabilityChain.objects.all()

    @extend_schema(
        tags=['Traceability'],
        summary='Get traceability summary for a beneficiary',
        description='Returns high-level counts and participating organizations.',
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class RebuildChainView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=['Traceability'],
        summary='Rebuild traceability chain from source events',
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request, fubt):
        TraceabilityService.rebuild_chain(fubt)
        return Response({'status': 'rebuilt', 'fubt': fubt})