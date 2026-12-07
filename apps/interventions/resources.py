# apps/interventions/resources.py
from import_export import resources, fields
from import_export.widgets import ForeignKeyWidget
from .models import DeliveryEvent, InterventionType, Program


class DeliveryEventResource(resources.ModelResource):
    # --- Declared fields (mapped to columns in the CSV) ---
    fubt = fields.Field(
        column_name='fubt',
        attribute='fubt',
    )
    intervention_code = fields.Field(
        column_name='intervention_code',
        attribute='intervention_type',
        widget=ForeignKeyWidget(InterventionType, field='code'),
    )
    program_code = fields.Field(
        column_name='program_code',
        attribute='program',
        widget=ForeignKeyWidget(Program, field='code'),
        default=None,
    )

    class Meta:
        model = DeliveryEvent
        fields = (
            'fubt',
            'intervention_code',
            'program_code',
            'event_date',
            'status',
            'county_code',
            'ward',
            'sub_county',
            'quantity',
            'unit',
            'batch_number',
            'data_source',
            'notes',
        )
        # Use the raw column names (as they appear in the CSV)
        import_id_fields = ('fubt', 'intervention_code', 'event_date')
        skip_unchanged = True
        report_skipped = True
        use_bulk = False  # Set to True if you have 10,000+ rows

    def before_import_row(self, row, **kwargs):
        """Fix Excel date/format issues before saving."""
        from datetime import datetime

        # Fix DD/MM/YYYY dates
        if row.get('event_date') and '/' in row['event_date']:
            try:
                row['event_date'] = datetime.strptime(
                    row['event_date'], '%d/%m/%Y'
                ).strftime('%Y-%m-%d')
            except ValueError:
                pass

        # Uppercase intervention code
        if row.get('intervention_code'):
            row['intervention_code'] = row['intervention_code'].strip().upper()

        # Uppercase county code
        if row.get('county_code'):
            row['county_code'] = row['county_code'].strip().upper()

        # Ensure status is uppercase
        if row.get('status'):
            row['status'] = row['status'].strip().upper()

        # Default status to DELIVERED
        if not row.get('status'):
            row['status'] = 'DELIVERED'

    def after_import_instance(self, instance, new, row_number=None, **kwargs):
        """Called after each row is saved | trigger traceability rebuild."""
        from apps.traceability.services import TraceabilityService

        if instance.fubt:
            TraceabilityService.rebuild_chain(instance.fubt)

        # Optional: Trigger anomaly detection (if Celery is running)
        try:
            from .tasks import scan_delivery_anomalies
            scan_delivery_anomalies.delay(str(instance.id))
        except Exception:
            pass
