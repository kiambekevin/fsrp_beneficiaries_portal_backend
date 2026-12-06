from .models import DeliveryEvent, ReviewFlag
from django.db import transaction
from django.utils import timezone
from apps.identity_vault.services import IdentityVaultService
from apps.beneficiaries.models import BeneficiaryProfile
from .models import DeliveryEvent, InterventionType
import logging

logger = logging.getLogger(__name__)


class AnomalyDetector:
    """
    Flags delivery events with suspicious characteristics for human review.
    """
    @staticmethod
    def check_event(event: DeliveryEvent):
        flags = []
        if event.quantity and event.quantity > 1000:
            flags.append("Quantity exceeds 1000 units")
        if not event.batch_number and event.intervention_type.code == 'VACCINATION':
            flags.append("Vaccination missing batch number")

        for reason in flags:
            ReviewFlag.objects.create(delivery_event=event, reason=reason, flagged_by='SYSTEM')
        return flags


class BeneficiaryIngestionService:
    @staticmethod
    @transaction.atomic
    def register_and_link(data: dict):
        """
        Ingests a beneficiary + optionally links a single intervention.
        Returns (profile, event_or_none).
        """
        # 1. Vault the PII (returns FUBT)
        fubt = IdentityVaultService.store_identity(
            national_id=str(data.get('national_id', '')),
            phone=data.get('phone', ''),
            full_name=data.get('full_name', 'Unknown'),
            county_code=data.get('county_code', 'UNK'),
            dob=str(data.get('dob', '')) if data.get('dob') else None,
        )

        # 2. Create/Update Profile
        profile, _ = BeneficiaryProfile.objects.update_or_create(
            fubt=fubt,
            defaults={
                'county_code': data.get('county_code', 'UNK'),
                'ward': data.get('ward', ''),
                'gender': data.get('gender', 'O'),
                'age_cohort': data.get('age_cohort', 'ADULT'),
                'primary_value_chain': data.get('value_chain', 'Unknown'),
                'kiamis_status': data.get('kiamis_status', 'VERIFIED'),
            }
        )

        # 3. Optionally create a Delivery Event
        event = None
        int_code = data.get('intervention_code')
        if int_code:
            try:
                int_type = InterventionType.objects.get(code=int_code)
                event_date = data.get('event_date') or timezone.now().date()

                event = DeliveryEvent.objects.create(
                    fubt=fubt,
                    intervention_type=int_type,
                    program_id=data.get('program_id'),
                    event_date=event_date,
                    status='DELIVERED',
                    county_code=data.get('county_code', 'UNK'),
                    ward=data.get('ward', ''),
                    quantity=data.get('quantity'),
                    unit=data.get('unit', ''),
                    batch_number=data.get('batch_number', ''),
                    data_source=data.get('data_source', 'BULK_IMPORT'),
                    notes=data.get('notes', ''),
                )

                # Trigger anomaly scan (lazy import to avoid circular dependency
                # between services.py and tasks.py)
                try:
                    from .tasks import scan_delivery_anomalies
                    scan_delivery_anomalies.delay(str(event.id))
                except Exception as e:
                    logger.warning(f"Could not trigger anomaly scan for {event.id}: {e}")

            except InterventionType.DoesNotExist:
                raise ValueError(f"Invalid intervention code: {int_code}")

        return profile, event