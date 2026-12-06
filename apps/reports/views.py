import uuid
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.http import FileResponse, Http404
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from .models import ReportJob, ReportTemplate
from .serializers import (
    ReportJobSerializer,
    ReportRequestSerializer,
    ReportTemplateSerializer,
)
from .services import ReportGenerator
from apps.core.permissions import IsAnalystOrAbove


class RequestReportView(APIView):
    permission_classes = [IsAnalystOrAbove]

    @extend_schema(
        tags=['Reports'],
        summary='Request a new report',
        description='Creates a report job (CSV/XLSX/PDF) with the supplied filters. Returns immediately; use /jobs/ to poll status.',
        request=ReportRequestSerializer,
        responses={202: ReportJobSerializer},
    )
    def post(self, request):
        serializer = ReportRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        job = ReportJob.objects.create(
            job_id=f"RPT-{uuid.uuid4().hex[:10].upper()}",
            report_type=data['report_type'],
            file_format=data['file_format'],
            filters=data.get('filters', {}),
            requested_by=request.user.email,
            requested_by_role=request.user.role,
            status='RUNNING',
            started_at=timezone.now(),
        )
        try:
            ReportGenerator.generate(job)
            job.status = 'COMPLETED'
            job.completed_at = timezone.now()
            job.save()
        except Exception as e:
            job.status = 'FAILED'
            job.error_message = str(e)
            job.save()
        return Response(ReportJobSerializer(job).data, status=status.HTTP_202_ACCEPTED)


class ReportJobListView(generics.ListAPIView):
    serializer_class = ReportJobSerializer
    permission_classes = [IsAuthenticated]
    ordering_fields = ['created_at']

    @extend_schema(
        tags=['Reports'],
        summary='List report jobs',
        parameters=[
            OpenApiParameter('report_type', OpenApiTypes.STR,
                             enum=['BENEFICIARIES', 'INTERVENTIONS', 'COOPERATIVES', 'ADVISORIES', 'TRACEABILITY']),
            OpenApiParameter('status', OpenApiTypes.STR,
                             enum=['QUEUED', 'RUNNING', 'COMPLETED', 'FAILED']),
        ],
    )
    def get_queryset(self):
        qs = ReportJob.objects.all()
        if self.request.user.role != 'ADMIN':
            qs = qs.filter(requested_by=self.request.user.email)
        rtype = self.request.query_params.get('report_type')
        if rtype:
            qs = qs.filter(report_type=rtype)
        st = self.request.query_params.get('status')
        if st:
            qs = qs.filter(status=st)
        return qs


class DownloadReportView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=['Reports'],
        summary='Download a generated report',
        description='Returns the file as attachment. Expires after 24 hours.',
        responses={200: OpenApiTypes.BINARY, 403: OpenApiTypes.OBJECT, 410: OpenApiTypes.OBJECT},
    )
    def get(self, request, job_id):
        try:
            job = ReportJob.objects.get(job_id=job_id)
        except ReportJob.DoesNotExist:
            raise Http404

        if job.requested_by != request.user.email and request.user.role != 'ADMIN':
            return Response({'error': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)

        if not job.file_path:
            return Response({'error': 'File expired or not ready'}, status=status.HTTP_410_GONE)

        if job.expires_at and job.expires_at < timezone.now():
            return Response({'error': 'Download link expired'}, status=status.HTTP_410_GONE)

        try:
            return FileResponse(
                open(job.file_path, 'rb'),
                as_attachment=True,
                filename=f"{job.report_type}_{job.job_id}.{job.file_format.lower()}",
            )
        except FileNotFoundError:
            raise Http404


class ReportTemplateViewSet(generics.ListCreateAPIView):
    queryset = ReportTemplate.objects.filter(is_active=True)
    serializer_class = ReportTemplateSerializer
    permission_classes = [IsAnalystOrAbove]

    @extend_schema(tags=['Reports'], summary='List or create scheduled report templates')
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(tags=['Reports'], summary='Create a new report template')
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)