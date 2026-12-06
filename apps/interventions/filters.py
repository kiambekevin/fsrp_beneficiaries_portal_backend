import django_filters
from .models import DeliveryEvent

class DeliveryEventFilter(django_filters.FilterSet):
    county = django_filters.CharFilter(field_name='county_code', lookup_expr='iexact')
    ward = django_filters.CharFilter(field_name='ward', lookup_expr='iexact')
    intervention = django_filters.CharFilter(field_name='intervention_type__code', lookup_expr='iexact')
    status = django_filters.CharFilter(field_name='status')
    date_from = django_filters.DateFilter(field_name='event_date', lookup_expr='gte')
    date_to = django_filters.DateFilter(field_name='event_date', lookup_expr='lte')
    program = django_filters.CharFilter(field_name='program__code', lookup_expr='iexact')

    class Meta:
        model = DeliveryEvent
        fields = ['county', 'ward', 'intervention', 'status', 'date_from', 'date_to', 'program']