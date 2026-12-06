import django_filters
from .models import BeneficiaryProfile

class BeneficiaryFilter(django_filters.FilterSet):
    county = django_filters.CharFilter(field_name='county_code', lookup_expr='iexact')
    ward = django_filters.CharFilter(field_name='ward', lookup_expr='iexact')
    value_chain = django_filters.CharFilter(field_name='primary_value_chain', lookup_expr='iexact')
    gender = django_filters.CharFilter(field_name='gender')
    age_cohort = django_filters.CharFilter(field_name='age_cohort')
    kyc_status = django_filters.CharFilter(field_name='kiamis_status')

    class Meta:
        model = BeneficiaryProfile
        fields = ['county', 'ward', 'value_chain', 'gender', 'age_cohort', 'kyc_status']