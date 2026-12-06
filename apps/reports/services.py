import csv
import os
import uuid
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from .models import ReportJob
from apps.beneficiaries.models import BeneficiaryProfile
from apps.interventions.models import DeliveryEvent
import logging

logger = logging.getLogger(__name__)

EXPORT_DIR = os.path.join(settings.BASE_DIR, 'storage', 'exports')
DOWNLOAD_TTL_HOURS = 24


class ReportGenerator:
    @staticmethod
    def generate_beneficiary_csv(job: ReportJob) -> str:
        """Generates a CSV of beneficiaries (PII masked)."""
        os.makedirs(EXPORT_DIR, exist_ok=True)
        filename = f"beneficiaries_{job.job_id}.csv"
        filepath = os.path.join(EXPORT_DIR, filename)

        qs = BeneficiaryProfile.objects.all()
        # Apply filters from job.filters
        if job.filters.get('county'):
            qs = qs.filter(county_code=job.filters['county'])
        if job.filters.get('ward'):
            qs = qs.filter(ward=job.filters['ward'])

        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['FUBT', 'County', 'Ward', 'Gender', 'Age Cohort',
                             'Value Chain', 'KIAMIS Status'])
            count = 0
            for b in qs.iterator():
                writer.writerow([
                    b.fubt, b.county_code, b.ward, b.gender,
                    b.age_cohort, b.primary_value_chain, b.kiamis_status
                ])
                count += 1

        job.row_count = count
        job.file_path = filepath
        job.file_size_bytes = os.path.getsize(filepath)
        job.download_token = uuid.uuid4().hex
        job.expires_at = timezone.now() + timedelta(hours=DOWNLOAD_TTL_HOURS)
        job.save()
        return filepath

    @staticmethod
    def generate_intervention_csv(job: ReportJob) -> str:
        os.makedirs(EXPORT_DIR, exist_ok=True)
        filename = f"interventions_{job.job_id}.csv"
        filepath = os.path.join(EXPORT_DIR, filename)

        qs = DeliveryEvent.objects.select_related('intervention_type').filter(status='DELIVERED')
        if job.filters.get('county'):
            qs = qs.filter(county_code=job.filters['county'])
        if job.filters.get('intervention'):
            qs = qs.filter(intervention_type__code=job.filters['intervention'])

        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['FUBT', 'Intervention', 'Event Date', 'County',
                             'Ward', 'Quantity', 'Unit', 'Source'])
            count = 0
            for e in qs.iterator():
                writer.writerow([
                    e.fubt, e.intervention_type.name, e.event_date,
                    e.county_code, e.ward, e.quantity, e.unit, e.data_source
                ])
                count += 1

        job.row_count = count
        job.file_path = filepath
        job.file_size_bytes = os.path.getsize(filepath)
        job.download_token = uuid.uuid4().hex
        job.expires_at = timezone.now() + timedelta(hours=DOWNLOAD_TTL_HOURS)
        job.save()
        return filepath

    @classmethod
    def generate(cls, job: ReportJob) -> str:
        """Router | dispatches to the correct generator."""
        dispatchers = {
            'BENEFICIARIES': cls.generate_beneficiary_csv,
            'INTERVENTIONS': cls.generate_intervention_csv,
        }
        handler = dispatchers.get(job.report_type)
        if not handler:
            raise ValueError(f"Unsupported report type: {job.report_type}")
        return handler(job)

    @staticmethod
    def cleanup_expired():
        """Deletes exports past their TTL. Called by daily Celery task."""
        now = timezone.now()
        expired = ReportJob.objects.filter(expires_at__lt=now, file_path__gt='')
        for job in expired:
            if job.file_path and os.path.exists(job.file_path):
                try:
                    os.remove(job.file_path)
                except OSError:
                    logger.warning(f"Could not delete {job.file_path}")
            job.file_path = ''
            job.download_token = ''
            job.save(update_fields=['file_path', 'download_token'])