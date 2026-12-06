from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone
from .models import LoginOTP

User = get_user_model()


# ============================================================
# STEP 1 | IDENTIFY (email / phone / national ID only)
# ============================================================
class LoginInitiateSerializer(serializers.Serializer):
    identifier = serializers.CharField(
        max_length=100,
        help_text="Email address, phone number (+254...), or national ID",
    )

    def validate_identifier(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('Identifier is required.')

        user = User.find_by_identifier(value)
        if not user:
            raise serializers.ValidationError('No account found for this identifier.')

        if user.is_locked:
            raise serializers.ValidationError(
                f'Account locked until {user.locked_until.isoformat()}'
            )
        if user.account_status != User.AccountStatus.ACTIVE:
            raise serializers.ValidationError(
                f'Account is {user.account_status.lower()}.'
            )
        if not user.has_valid_access_window:
            raise serializers.ValidationError('Account access has expired.')

        self.user = user
        return value


class LoginChallengeResponseSerializer(serializers.Serializer):
    channel = serializers.CharField()
    destination = serializers.CharField()
    expires_in_seconds = serializers.IntegerField()
    message = serializers.CharField()


# ============================================================
# STEP 2 | VERIFY (identifier + OTP → JWT)
# ============================================================
class OTPVerifySerializer(serializers.Serializer):
    identifier = serializers.CharField(max_length=100)
    otp = serializers.CharField(max_length=6, min_length=6)

    def validate(self, attrs):
        user = User.find_by_identifier(attrs['identifier'].strip())
        if not user:
            raise serializers.ValidationError({'identifier': 'No account found.'})

        otp_record = (
            LoginOTP.objects
            .filter(user=user, purpose=LoginOTP.Purpose.LOGIN, is_consumed=False)
            .order_by('-created_at')
            .first()
        )
        if not otp_record:
            raise serializers.ValidationError(
                {'otp': 'No pending OTP. Please request a new one.'}
            )
        if otp_record.is_expired:
            raise serializers.ValidationError({'otp': 'OTP expired. Request a new one.'})
        if otp_record.is_locked:
            raise serializers.ValidationError(
                {'otp': 'Too many attempts. Request a new OTP.'}
            )

        expected_hash = LoginOTP.hash_otp(attrs['otp'])
        if expected_hash != otp_record.otp_hash:
            otp_record.attempts += 1
            otp_record.save(update_fields=['attempts'])
            raise serializers.ValidationError({'otp': 'Incorrect OTP.'})

        attrs['user'] = user
        attrs['otp_record'] = otp_record
        return attrs


# ============================================================
# REGISTRATION
# ============================================================
class RegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            'email', 'full_name', 'phone', 'national_id',
            'role', 'county_code', 'organization', 'organization_type',
        ]

    def validate(self, attrs):
        if not attrs.get('email') and not attrs.get('phone') and not attrs.get('national_id'):
            raise serializers.ValidationError(
                'At least one of email, phone, or national ID is required.'
            )
        return attrs

    def create(self, validated_data):
        validated_data['registration_source'] = User.RegistrationSource.SELF_REGISTER
        validated_data['account_status'] = User.AccountStatus.PENDING
        validated_data['requested_role'] = validated_data.pop('role', User.Role.PUBLIC)
        validated_data['role'] = User.Role.PUBLIC
        return User.objects.create_user(**validated_data)


# ============================================================
# PROFILE
# ============================================================
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            'id', 'email', 'full_name', 'phone', 'role',
            'county_code', 'organization', 'organization_type',
            'account_status', 'email_verified', 'phone_verified',
            'mfa_enabled', 'last_login', 'preferred_language',
        ]
        read_only_fields = [
            'id', 'role', 'account_status', 'email_verified',
            'phone_verified', 'last_login',
        ]