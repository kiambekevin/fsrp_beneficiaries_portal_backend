from rest_framework import serializers
from .models import BeneficiaryProfile


class BeneficiaryListSerializer(serializers.ModelSerializer):
    class Meta:
        model = BeneficiaryProfile
        fields = [
            'fubt', 'county_code', 'ward', 'gender', 'age_cohort',
            'primary_value_chain', 'kiamis_status',
        ]


class BeneficiaryDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = BeneficiaryProfile
        fields = '__all__'
        read_only_fields = ['fubt', 'created_at', 'updated_at']


class BeneficiaryRegistrationSerializer(serializers.Serializer):
    # --- Identity (goes to vault) ---
    national_id = serializers.CharField(max_length=20, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    full_name = serializers.CharField(max_length=200)
    county_code = serializers.CharField(max_length=10)
    dob = serializers.DateField(required=False, allow_null=True)

    # --- Profile ---
    ward = serializers.CharField(max_length=100, required=False, allow_blank=True)
    gender = serializers.ChoiceField(choices=['M', 'F', 'O'], required=False, default='O')
    age_cohort = serializers.ChoiceField(
        choices=['YOUTH', 'ADULT', 'SENIOR'], required=False, default='ADULT'
    )
    value_chain = serializers.CharField(max_length=50, required=False, allow_blank=True)
    kiamis_status = serializers.ChoiceField(
        choices=['PENDING', 'VERIFIED', 'REJECTED'], required=False, default='VERIFIED'
    )

    # --- Optional: Link an intervention at the same time ---
    intervention_code = serializers.CharField(max_length=50, required=False, allow_blank=True)
    quantity = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, allow_null=True)
    unit = serializers.CharField(max_length=20, required=False, allow_blank=True)
    batch_number = serializers.CharField(max_length=100, required=False, allow_blank=True)
    event_date = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        if not any([attrs.get('national_id'), attrs.get('phone')]):
            raise serializers.ValidationError(
                'At least one of national_id or phone is required.'
            )
        return attrs