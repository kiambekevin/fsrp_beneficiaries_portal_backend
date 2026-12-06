from apps.consent_rights.services import ConsentEngine
from .models import EngagementLog, AgtechPartner
import logging

logger = logging.getLogger(__name__)


class WebhookIngestionService:
    @staticmethod
    def ingest_event(partner_id: str, event_data: dict) -> EngagementLog:
        """
        Ingests a webhook event from an agtech partner.
        Enforces consent before storing.
        """
        partner = AgtechPartner.objects.get(partner_id=partner_id)

        fubt = event_data.get('fubt')
        event_type = event_data.get('event_type', 'ADVISORY')

        # Consent Gatekeeper
        has_consent = ConsentEngine.has_consent(fubt, 'THIRD_PARTY_SHARING')
        if not has_consent:
            logger.warning(f"Consent missing for {fubt} from {partner_id}. Rejecting.")
            raise PermissionError(f"Beneficiary {fubt} has not consented to third-party sharing.")

        log = EngagementLog.objects.create(
            partner=partner,
            fubt=fubt,
            event_type=event_type,
            consent_verified=True,
            payload=event_data.get('payload', {}),
            occurred_at=event_data.get('occurred_at'),
            external_reference=event_data.get('reference', ''),
        )
        return log