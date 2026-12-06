import secrets
from datetime import timedelta
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from apps.core.privacy import mask_sensitive_data
from .models import CustomUser, LoginOTP
import logging

logger = logging.getLogger(__name__)

OTP_TTL_MINUTES = 5


class OTPDispatcher:
    @staticmethod
    def generate_otp() -> str:
        return f"{secrets.randbelow(1_000_000):06d}"

    @staticmethod
    def choose_channel(user: CustomUser):
        """Prefer SMS if phone verified, otherwise email."""
        if user.phone and user.phone_verified:
            return LoginOTP.Channel.SMS, user.phone
        return LoginOTP.Channel.EMAIL, user.email

    @staticmethod
    def send_via_sms(phone: str, otp: str):
        from apps.advisories.services import SMSGateway
        body = f"Your FSRP Kenya code is {otp}. Valid {OTP_TTL_MINUTES} min. Do not share."
        SMSGateway.send(phone, body)

    @staticmethod
    def send_via_email(email: str, otp: str, user: CustomUser):
        subject = "FSRP Kenya | Login Verification Code"
        message = (
            f"Hello {user.full_name},\n\n"
            f"Your FSRP Kenya login verification code is: {otp}\n\n"
            f"This code is valid for {OTP_TTL_MINUTES} minutes.\n"
            f"If you did not request this code, contact support@fsrp.go.ke immediately.\n\n"
            f"| FSRP Kenya Team"
        )
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )

    @classmethod
    def issue_otp(cls, user: CustomUser, request=None) -> LoginOTP:
        """Invalidate previous OTPs, generate new one, send via SMS or Email."""
        LoginOTP.objects.filter(
            user=user, purpose=LoginOTP.Purpose.LOGIN, is_consumed=False,
        ).update(is_consumed=True)

        otp = cls.generate_otp()
        channel, destination = cls.choose_channel(user)

        record = LoginOTP.objects.create(
            user=user,
            otp_hash=LoginOTP.hash_otp(otp),
            channel=channel,
            destination=mask_sensitive_data(destination, visible_prefix=3, visible_suffix=2),
            expires_at=timezone.now() + timedelta(minutes=OTP_TTL_MINUTES),
            ip_address=(request.META.get('REMOTE_ADDR') if request else None),
            user_agent=(request.META.get('HTTP_USER_AGENT', '')[:255] if request else ''),
        )

        try:
            if channel == LoginOTP.Channel.SMS:
                cls.send_via_sms(destination, otp)
            else:
                cls.send_via_email(destination, otp, user)
        except Exception as e:
            logger.exception(f"OTP dispatch failed for {user.email}: {e}")
            record.delete()
            raise

        return record

    @classmethod
    def verify_otp(cls, user: CustomUser, otp: str) -> bool:
        record = (
            LoginOTP.objects
            .filter(user=user, purpose=LoginOTP.Purpose.LOGIN, is_consumed=False)
            .order_by('-created_at')
            .first()
        )
        if not record or not record.is_valid:
            return False
        if LoginOTP.hash_otp(otp) != record.otp_hash:
            record.attempts += 1
            record.save(update_fields=['attempts'])
            return False

        record.verified_at = timezone.now()
        record.is_consumed = True
        record.save(update_fields=['verified_at', 'is_consumed'])

        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login_ip = record.ip_address
        user.last_login_user_agent = record.user_agent
        user.last_login = timezone.now()
        user.save(update_fields=[
            'failed_login_attempts', 'locked_until',
            'last_login_ip', 'last_login_user_agent', 'last_login',
        ])
        return True


class AccountApprovalService:
    @staticmethod
    def approve(user: CustomUser, approved_by: CustomUser, final_role: str = None):
        user.account_status = CustomUser.AccountStatus.ACTIVE
        user.approved_by = approved_by
        user.approved_at = timezone.now()
        if final_role:
            user.role = final_role
        elif user.requested_role:
            user.role = user.requested_role
        user.save(update_fields=['account_status', 'approved_by', 'approved_at', 'role'])
        return user

    @staticmethod
    def reject(user: CustomUser, reason: str = ''):
        user.account_status = CustomUser.AccountStatus.DEACTIVATED
        user.deactivation_reason = reason or 'Registration rejected by admin.'
        user.deactivated_at = timezone.now()
        user.save(update_fields=['account_status', 'deactivation_reason', 'deactivated_at'])