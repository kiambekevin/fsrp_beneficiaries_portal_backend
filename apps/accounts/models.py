from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils import timezone
from apps.core.models import TimeStampedModel
import hashlib


class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('email_verified', True)
        extra_fields.setdefault('role', CustomUser.Role.ADMIN)
        extra_fields.setdefault('account_status', CustomUser.AccountStatus.ACTIVE)
        return self.create_user(email, password, **extra_fields)


class CustomUser(AbstractBaseUser, PermissionsMixin, TimeStampedModel):
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'System Administrator'
        DPO = 'DPO', 'Data Protection Officer'
        DATA_STEWARD = 'DATA_STEWARD', 'Data Steward'
        NATIONAL_OFFICER = 'NATIONAL_OFFICER', 'National Officer'
        COUNTY_OFFICER = 'COUNTY_OFFICER', 'County Officer'
        SUPERVISOR = 'SUPERVISOR', 'Field Supervisor'
        FIELD_OFFICER = 'FIELD_OFFICER', 'Field Officer'
        ANALYST = 'ANALYST', 'M&E Analyst'
        REVIEWER = 'REVIEWER', 'Report Approver'
        AUDITOR = 'AUDITOR', 'Read-Only Auditor'
        PARTNER = 'PARTNER', 'Implementing Partner'
        ADMIN_SUPPORT = 'ADMIN_SUPPORT', 'Administrative Support'
        PUBLIC = 'PUBLIC', 'Public'

    class AccountStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending Approval'
        ACTIVE = 'ACTIVE', 'Active'
        SUSPENDED = 'SUSPENDED', 'Suspended'
        DEACTIVATED = 'DEACTIVATED', 'Deactivated'

    class RegistrationSource(models.TextChoices):
        SELF_REGISTER = 'SELF_REGISTER', 'Self Registration'
        ADMIN_INVITE = 'ADMIN_INVITE', 'Admin Invitation'
        SSO = 'SSO', 'Single Sign-On'
        IMPORT = 'IMPORT', 'Bulk Import'

    class OrganizationType(models.TextChoices):
        GOVERNMENT = 'GOVERNMENT', 'Government / Ministry'
        NGO = 'NGO', 'Non-Governmental Organization'
        PRIVATE = 'PRIVATE', 'Private Sector'
        ACADEMIC = 'ACADEMIC', 'Academic / Research'
        CITIZEN = 'CITIZEN', 'Individual / Citizen'

    # --- Core Identity & Contact ---
    email = models.EmailField(unique=True, db_index=True)
    full_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20, blank=True, db_index=True)
    secondary_phone = models.CharField(max_length=20, blank=True)
    employee_id = models.CharField(max_length=50, blank=True, db_index=True)

    # --- Login Identifiers ---
    national_id = models.CharField(max_length=20, blank=True, db_index=True)
    national_id_hash = models.CharField(max_length=128, blank=True, db_index=True)
    phone_hash = models.CharField(max_length=128, blank=True, db_index=True)

    # --- Role & Jurisdictional Scope ---
    role = models.CharField(
        max_length=25, choices=Role.choices, default=Role.PUBLIC, db_index=True,
    )
    requested_role = models.CharField(max_length=25, choices=Role.choices, blank=True)
    county_code = models.CharField(max_length=10, blank=True, db_index=True)
    sub_county_code = models.CharField(max_length=20, blank=True)
    ward_code = models.CharField(max_length=20, blank=True)

    # --- Organizational Context ---
    organization = models.CharField(max_length=200, blank=True)
    organization_type = models.CharField(
        max_length=20, choices=OrganizationType.choices, default=OrganizationType.CITIZEN,
    )
    department = models.CharField(max_length=150, blank=True)
    job_title = models.CharField(max_length=150, blank=True)
    assigned_supervisor = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='supervised_users',
    )

    # --- Registration, Verification & Lifecycle ---
    registration_source = models.CharField(
        max_length=20, choices=RegistrationSource.choices,
        default=RegistrationSource.SELF_REGISTER,
    )
    account_status = models.CharField(
        max_length=20, choices=AccountStatus.choices,
        default=AccountStatus.PENDING, db_index=True,
    )
    email_verified = models.BooleanField(default=False)
    email_verification_sent_at = models.DateTimeField(null=True, blank=True)
    phone_verified = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    approved_by = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='approved_users',
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    data_access_expires_at = models.DateTimeField(null=True, blank=True)
    deactivated_at = models.DateTimeField(null=True, blank=True)
    deactivation_reason = models.CharField(max_length=255, blank=True)

    # --- Security & Login Auditing ---
    mfa_enabled = models.BooleanField(default=True)  # Passwordless = MFA by default
    must_change_password = models.BooleanField(default=False)
    password_changed_at = models.DateTimeField(null=True, blank=True)
    failed_login_attempts = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)
    last_login_user_agent = models.CharField(max_length=255, blank=True)

    # --- Compliance & Preferences ---
    terms_accepted_at = models.DateTimeField(null=True, blank=True)
    privacy_policy_accepted_at = models.DateTimeField(null=True, blank=True)
    privacy_policy_version = models.CharField(max_length=20, blank=True)
    digest_opt_in = models.BooleanField(default=False)
    preferred_language = models.CharField(max_length=10, default='en')
    timezone = models.CharField(max_length=50, default='Africa/Nairobi')

    objects = CustomUserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['national_id_hash']),
            models.Index(fields=['phone_hash']),
            models.Index(fields=['account_status', 'role']),
        ]

    def __str__(self):
        return f"{self.email} ({self.role})"

    def save(self, *args, **kwargs):
        if self.phone:
            self.phone_hash = hashlib.sha256(f"PHONE:{self.phone}".encode()).hexdigest()
        if self.national_id:
            self.national_id_hash = hashlib.sha256(f"NATIONAL_ID:{self.national_id}".encode()).hexdigest()
        super().save(*args, **kwargs)

    @property
    def is_locked(self) -> bool:
        return bool(self.locked_until and self.locked_until > timezone.now())

    @property
    def has_valid_access_window(self) -> bool:
        if self.data_access_expires_at and self.data_access_expires_at <= timezone.now():
            return False
        return self.is_active and self.account_status == self.AccountStatus.ACTIVE

    @classmethod
    def find_by_identifier(cls, identifier: str):
        """Find user by email, phone (+254...), or national ID. Returns user or None."""
        if not identifier:
            return None
        identifier = identifier.strip()

        # Email
        if '@' in identifier:
            return cls.objects.filter(email__iexact=identifier).first()

        # Phone
        cleaned = identifier.replace(' ', '').replace('-', '')
        if cleaned.startswith('+') or cleaned.isdigit():
            phone_hash = hashlib.sha256(f"PHONE:{cleaned}".encode()).hexdigest()
            user = cls.objects.filter(phone_hash=phone_hash).first()
            if user:
                return user
            if len(cleaned) <= 10:
                nid_hash = hashlib.sha256(f"NATIONAL_ID:{cleaned}".encode()).hexdigest()
                return cls.objects.filter(national_id_hash=nid_hash).first()
            return None

        # Fallback national ID
        nid_hash = hashlib.sha256(f"NATIONAL_ID:{identifier}".encode()).hexdigest()
        return cls.objects.filter(national_id_hash=nid_hash).first()


class LoginOTP(TimeStampedModel):
    """One-Time Password issued during login. Lookup by (user, purpose)."""
    class Channel(models.TextChoices):
        EMAIL = 'EMAIL', 'Email'
        SMS = 'SMS', 'SMS'

    class Purpose(models.TextChoices):
        LOGIN = 'LOGIN', 'Login Verification'
        PASSWORD_RESET = 'PASSWORD_RESET', 'Password Reset'
        EMAIL_VERIFY = 'EMAIL_VERIFY', 'Email Verification'

    user = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name='otps'
    )
    otp_hash = models.CharField(
        max_length=128,
        help_text="SHA-256 hash of the OTP | raw OTP never stored",
    )
    channel = models.CharField(max_length=10, choices=Channel.choices)
    destination = models.CharField(
        max_length=255,
        help_text="Masked email or phone the OTP was sent to",
    )
    purpose = models.CharField(
        max_length=20, choices=Purpose.choices, default=Purpose.LOGIN,
    )
    expires_at = models.DateTimeField(db_index=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    max_attempts = models.PositiveSmallIntegerField(default=5)
    is_consumed = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'purpose', 'is_consumed']),
        ]

    def __str__(self):
        return f"{self.user.email} | {'used' if self.is_consumed else 'pending'}"

    @property
    def is_expired(self) -> bool:
        return timezone.now() > self.expires_at

    @property
    def is_locked(self) -> bool:
        return self.attempts >= self.max_attempts

    @property
    def is_valid(self) -> bool:
        return (
            not self.is_consumed
            and not self.is_expired
            and not self.is_locked
            and self.verified_at is None
        )

    @staticmethod
    def hash_otp(otp: str) -> str:
        return hashlib.sha256(f"OTP:{otp}".encode()).hexdigest()