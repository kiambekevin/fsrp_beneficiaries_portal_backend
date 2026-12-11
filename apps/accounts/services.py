import secrets
import logging
from datetime import timedelta

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import timezone

from apps.core.privacy import mask_sensitive_data

from .models import CustomUser, LoginOTP

logger = logging.getLogger(__name__)

OTP_TTL_MINUTES = 5


class OTPDispatcher:
    # ------------------------------------------------------------------ #
    # OTP generation
    # ------------------------------------------------------------------ #
    @staticmethod
    def generate_otp() -> str:
        return f"{secrets.randbelow(1_000_000):06d}"

    # ------------------------------------------------------------------ #
    # Channel selection  →  EMAIL by default, SMS only as fallback
    # ------------------------------------------------------------------ #
    @staticmethod
    def choose_channel(user: CustomUser):
        """
        Default OTP channel is EMAIL.

        Precedence:
          1. Email — the default verification channel for all users.
          2. SMS   — fallback only when the user has no email on file.

        Note: a verified phone no longer diverts delivery to SMS. If you
        need SMS-first routing later, add an explicit per-user preference
        field rather than inferring from `phone_verified`.
        """
        if user.email:
            return LoginOTP.Channel.EMAIL, user.email
        if user.phone:
            return LoginOTP.Channel.SMS, user.phone
        raise ValueError(
            f"User {user.pk} has neither an email nor a phone; "
            f"cannot dispatch OTP."
        )

    # ------------------------------------------------------------------ #
    # Transport: SMS
    # ------------------------------------------------------------------ #
    @staticmethod
    def send_via_sms(phone: str, otp: str):
        from apps.advisories.services import SMSGateway

        body = (
            f"Your FSRP Kenya code is {otp}. "
            f"Valid {OTP_TTL_MINUTES} min. Do not share."
        )
        SMSGateway.send(phone, body)

    # ------------------------------------------------------------------ #
    # Transport: Email  →  branded HTML + plain-text fallback
    # ------------------------------------------------------------------ #
    @staticmethod
    def send_via_email(email: str, otp: str, user: CustomUser):
        if not email:
            raise ValueError(f"User {user.pk} has no email; cannot send OTP.")

        subject = "FSRP Kenya | Login Verification Code"

        context = {
            "user": user,
            "otp": otp,
            "ttl_minutes": OTP_TTL_MINUTES,
            "support_email": "support@fsrp.go.ke",
        }

        # 1. Plain-text fallback (old clients, screen readers, smartwatches)
        text_message = render_to_string("emails/otp_login.txt", context)

        # 2. HTML version (branded)
        html_message = render_to_string("emails/otp_login.html", context)

        # 3. Multi-part email: text + html alternative
        msg = EmailMultiAlternatives(
            subject=subject,
            body=text_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[email],
        )
        msg.attach_alternative(html_message, "text/html")
        

        # 4. Send; fail_silently=False so SMTP errors surface
        msg.send(fail_silently=False)

        logger.info(
            "OTP→EMAIL sent to=%r subject=%r", email, subject,
        )

    # ------------------------------------------------------------------ #
    # Issue
    # ------------------------------------------------------------------ #
    @classmethod
    def issue_otp(cls, user: CustomUser, request=None) -> LoginOTP:
        """Invalidate previous OTPs, generate a new one, and dispatch it.

        Channel is chosen by `choose_channel` (email-first). The stored
        `destination` is masked; the raw destination is only used for
        the actual send.
        """
        # Invalidate any still-pending LOGIN OTPs for this user.
        LoginOTP.objects.filter(
            user=user,
            purpose=LoginOTP.Purpose.LOGIN,
            is_consumed=False,
        ).update(is_consumed=True)

        otp = cls.generate_otp()
        channel, destination = cls.choose_channel(user)

        record = LoginOTP.objects.create(
            user=user,
            otp_hash=LoginOTP.hash_otp(otp),
            channel=channel,
            destination=mask_sensitive_data(
                destination, visible_prefix=3, visible_suffix=2,
            ),
            expires_at=timezone.now() + timedelta(minutes=OTP_TTL_MINUTES),
            ip_address=(request.META.get("REMOTE_ADDR") if request else None),
            user_agent=(
                request.META.get("HTTP_USER_AGENT", "")[:255] if request else ""
            ),
        )

        try:
            if channel == LoginOTP.Channel.SMS:
                cls.send_via_sms(destination, otp)
            else:
                cls.send_via_email(destination, otp, user)
        except Exception as e:
            logger.exception("OTP dispatch failed for %s: %s", user.email, e)
            record.delete()
            raise

        return record

    # ------------------------------------------------------------------ #
    # Verify
    # ------------------------------------------------------------------ #
    @classmethod
    def verify_otp(cls, user: CustomUser, otp: str) -> bool:
        record = (
            LoginOTP.objects
            .filter(
                user=user,
                purpose=LoginOTP.Purpose.LOGIN,
                is_consumed=False,
            )
            .order_by("-created_at")
            .first()
        )
        if not record or not record.is_valid:
            return False

        if LoginOTP.hash_otp(otp) != record.otp_hash:
            record.attempts += 1
            record.save(update_fields=["attempts"])
            return False

        record.verified_at = timezone.now()
        record.is_consumed = True
        record.save(update_fields=["verified_at", "is_consumed"])

        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login_ip = record.ip_address
        user.last_login_user_agent = record.user_agent
        user.last_login = timezone.now()
        user.save(update_fields=[
            "failed_login_attempts",
            "locked_until",
            "last_login_ip",
            "last_login_user_agent",
            "last_login",
        ])
        return True


class AccountApprovalService:
    @staticmethod
    def approve(
        user: CustomUser,
        approved_by: CustomUser,
        final_role: str | None = None,
    ):
        user.account_status = CustomUser.AccountStatus.ACTIVE
        user.approved_by = approved_by
        user.approved_at = timezone.now()
        if final_role:
            user.role = final_role
        elif user.requested_role:
            user.role = user.requested_role
        user.save(update_fields=[
            "account_status", "approved_by", "approved_at", "role",
        ])
        return user

    @staticmethod
    def reject(user: CustomUser, reason: str = ""):
        user.account_status = CustomUser.AccountStatus.DEACTIVATED
        user.deactivation_reason = reason or "Registration rejected by admin."
        user.deactivated_at = timezone.now()
        user.save(update_fields=[
            "account_status", "deactivation_reason", "deactivated_at",
        ])
