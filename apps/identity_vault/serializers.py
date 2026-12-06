from rest_framework import serializers


class IdentityCreateSerializer(serializers.Serializer):
    national_id = serializers.CharField(
        max_length=20, help_text="Beneficiary's national ID number"
    )
    phone = serializers.CharField(
        max_length=20, help_text="Phone number in E.164 format (+254...)"
    )
    full_name = serializers.CharField(
        max_length=200, help_text="Full legal name"
    )
    county_code = serializers.CharField(
        max_length=10, help_text="3-letter county code (e.g., NYR, NAI, MOM)"
    )
    dob = serializers.DateField(
        required=False, allow_null=True, help_text="Date of birth (YYYY-MM-DD)"
    )


class IdentityResponseSerializer(serializers.Serializer):
    fubt = serializers.CharField()
    national_id = serializers.CharField()
    phone = serializers.CharField()
    full_name = serializers.CharField()
    dob = serializers.DateField(allow_null=True)


class RedactRequestSerializer(serializers.Serializer):
    reason = serializers.CharField(
        required=False, allow_blank=True,
        help_text="Optional reason for redaction (e.g., DSR reference)"
    )