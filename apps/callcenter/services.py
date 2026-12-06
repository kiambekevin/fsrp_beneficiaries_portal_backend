from django.utils import timezone
from .models import CallCenterInteraction
import uuid


class CallLogService:
    @staticmethod
    def log_call(data: dict) -> CallCenterInteraction:
        """Registers an interaction from the CTI (Computer-Telephony Integration) webhook."""
        return CallCenterInteraction.objects.create(
            interaction_id=f"CALL-{uuid.uuid4().hex[:8].upper()}",
            fubt=data.get('fubt', ''),
            caller_phone_masked=data['phone'][:4] + '****',
            channel=data.get('channel', 'INBOUND'),
            topic=data.get('topic', 'OTHER'),
            agent_id=data.get('agent_id', 'UNASSIGNED'),
            duration_seconds=data.get('duration', 0),
            outcome=data.get('outcome', 'RESOLVED'),
            escalation_flag=data.get('escalate', False),
            consent_verified=data.get('consent_verified', False),
            occurred_at=timezone.now(),
            notes=data.get('notes', ''),
        )

    @staticmethod
    def escalate_to_queue(interaction: CallCenterInteraction, assigned_to: str):
        from .models import CallbackQueue
        from datetime import timedelta
        return CallbackQueue.objects.create(
            interaction=interaction,
            scheduled_at=timezone.now() + timedelta(days=1),
            assigned_to=assigned_to,
        )