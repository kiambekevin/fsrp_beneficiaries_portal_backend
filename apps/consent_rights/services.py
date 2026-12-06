from django.utils import timezone
from datetime import timedelta
from .models import ConsentRecord, DataSubjectRequest
import uuid


class ConsentEngine:
    @staticmethod
    def has_consent(fubt: str, purpose: str) -> bool:
        return ConsentRecord.objects.filter(
            fubt=fubt, purpose=purpose, is_granted=True, withdrawn_at__isnull=True
        ).exists()

    @staticmethod
    def withdraw_consent(fubt: str, purpose: str):
        ConsentRecord.objects.filter(
            fubt=fubt, purpose=purpose, withdrawn_at__isnull=True
        ).update(withdrawn_at=timezone.now())


class USSDHandler:
    """
    Handles USSD self-service menu.
    """
    MENU = {
        "1": "Check my data",
        "2": "Withdraw consent",
        "3": "Request data deletion",
        "4": "Speak to agent",
    }

    @classmethod
    def process_input(cls, fubt: str, user_input: str) -> str:
        if user_input == "1":
            return "Your data is held securely by FSRP. Dial 2 to withdraw consent."
        if user_input == "2":
            ConsentEngine.withdraw_consent(fubt, 'SERVICE_DELIVERY')
            return "Consent withdrawn. You will no longer receive advisories."
        if user_input == "3":
            cls.create_dsr(fubt, 'ERASE')
            return "Your erasure request has been logged. We will respond within 30 days."
        if user_input == "4":
            return "Transferring to agent..."
        return "Invalid option. Please try again."

    @staticmethod
    def create_dsr(fubt: str, request_type: str):
        return DataSubjectRequest.objects.create(
            request_id=f"DSR-{uuid.uuid4().hex[:8].upper()}",
            fubt=fubt,
            request_type=request_type,
            sla_deadline=timezone.now() + timedelta(days=30),
        )