from django.utils import timezone
from .models import AdvisoryCampaign, DeliveryReceipt
from apps.consent_rights.services import ConsentEngine
import logging

logger = logging.getLogger(__name__)


class SMSGateway:
    """
    Adapter for Africa's Talking / Twilio.
    """
    @staticmethod
    def send(phone: str, message: str) -> dict:
        # In production: call actual API
        logger.info(f"[SMS] To {phone[:4]}****: {message[:50]}...")
        return {"status": "SENT", "message_id": f"MSG-{timezone.now().timestamp()}"}


class AdvisoryDispatcher:
    @classmethod
    def dispatch_campaign(cls, campaign_id: str, recipients: list):
        """
        recipients: list of dicts [{'fubt': '...', 'phone': '...', 'opted_in': True}]
        """
        campaign = AdvisoryCampaign.objects.get(campaign_id=campaign_id)
        campaign.status = 'SENDING'
        campaign.save()

        sent_count = 0
        for r in recipients:
            fubt = r['fubt']

            # Consent gatekeeper
            if not ConsentEngine.has_consent(fubt, 'MARKETING'):
                DeliveryReceipt.objects.create(
                    campaign=campaign, fubt=fubt, channel='SMS',
                    phone_masked=r['phone'][:4] + '****',
                    status='OPTED_OUT'
                )
                continue

            result = SMSGateway.send(r['phone'], campaign.body)
            DeliveryReceipt.objects.create(
                campaign=campaign, fubt=fubt, channel='SMS',
                phone_masked=r['phone'][:4] + '****',
                status=result['status'],
                external_message_id=result['message_id'],
            )
            sent_count += 1

        campaign.status = 'COMPLETED'
        campaign.sent_at = timezone.now()
        campaign.save()
        logger.info(f"Campaign {campaign_id}: {sent_count}/{len(recipients)} delivered")