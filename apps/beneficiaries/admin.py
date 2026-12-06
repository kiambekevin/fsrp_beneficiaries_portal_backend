from django.contrib import admin
from import_export import resources, fields, widgets
from import_export.admin import ImportExportModelAdmin
from unfold.admin import ModelAdmin
from datetime import datetime

from .models import BeneficiaryProfile
from apps.interventions.services import BeneficiaryIngestionService

class FlexibleDateWidget(widgets.DateWidget):
    # Put "%d/%m/%Y" first if your source sheets use DD/MM/YYYY
    FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y")

    def clean(self, value, row=None, *args, **kwargs):
        if not value:
            return None
        if hasattr(value, "date"):
            return value.date()
        if isinstance(value, str):
            raw = value.strip()
            for fmt in self.FORMATS:
                try:
                    return datetime.strptime(raw, fmt).date()
                except ValueError:
                    continue
        return super().clean(value, row=row, *args, **kwargs)
    


class BeneficiaryResource(resources.ModelResource):
    """
    Custom resource that maps CSV headers to the BeneficiaryIngestionService.
    We declare the input fields explicitly so import-export knows what to expect.
    """
    # --- INPUT FIELDS (what the CSV contains) ---
    full_name = fields.Field(column_name='full_name', attribute='full_name')
    national_id = fields.Field(column_name='national_id', attribute='national_id')
    phone = fields.Field(column_name='phone', attribute='phone')
    dob = fields.Field(column_name='dob', attribute='dob')
    
    # Intervention fields
    intervention_code = fields.Field(column_name='intervention_code', attribute='intervention_code')
    quantity = fields.Field(column_name='quantity', attribute='quantity')
    unit = fields.Field(column_name='unit', attribute='unit')
    batch_number = fields.Field(column_name='batch_number', attribute='batch_number')
    event_date = fields.Field(column_name='event_date', attribute='event_date', widget=FlexibleDateWidget(),)
    notes = fields.Field(column_name='notes', attribute='notes')

    class Meta:
        model = BeneficiaryProfile
        # These are the ONLY fields we want to show in the import UI
        fields = (
            'full_name', 'national_id', 'phone', 'dob',
            'county_code', 'sub_county', 'ward', 'village',
            'gender', 'age_cohort', 'primary_value_chain',
            'kiamis_status',
            'intervention_code', 'quantity', 'unit', 
            'batch_number', 'event_date', 'notes'
        )
        # CRITICAL: Disable the ID check because FUBT is generated, not provided
        import_id_fields = ()
        skip_unchanged = True
        report_skipped = False
        # Do not include 'fubt' in exports either (it's the output, not input)
        exclude = ('id', 'fubt', 'created_at', 'updated_at', 'land_size_acres', 'is_vulnerable')

    def before_import_row(self, row, row_number=None, **kwargs):
        """Validate and fix formatting before it hits the service."""
        if not row.get('full_name'):
            raise ValueError(f"Row {row_number}: full_name is required.")
        if not row.get('county_code'):
            raise ValueError(f"Row {row_number}: county_code is required.")
        if not row.get('national_id') and not row.get('phone'):
            raise ValueError(f"Row {row_number}: national_id or phone is required.")

        # Fix Excel scientific notation (e.g., 2.54712E+11)
        phone = str(row.get('phone', '')).strip()
        if 'E+' in phone.upper():
            try:
                phone = str(int(float(phone)))
            except ValueError:
                pass
        row['phone'] = phone

        # Fix dates (DD/MM/YYYY -> YYYY-MM-DD)
        event_date = row.get('event_date')
        if event_date and '/' in event_date:
            try:
                parsed = datetime.strptime(event_date, '%d/%m/%Y')
                row['event_date'] = parsed.strftime('%Y-%m-%d')
            except ValueError:
                raise ValueError(f"Row {row_number}: Invalid date format '{event_date}'. Use YYYY-MM-DD.")

    def import_row(self, row, instance_loader, **kwargs):
        """
        Bypass default ORM save and route through BeneficiaryIngestionService.
        This handles encryption, FUBT generation, profile creation, and intervention linking.
        """
        data = {
            'full_name': row.get('full_name', '').strip(),
            'national_id': row.get('national_id', '').strip(),
            'phone': row.get('phone', '').strip(),
            'county_code': row.get('county_code', '').strip().upper(),
            'dob': row.get('dob') or None,
            'sub_county': row.get('sub_county', '').strip(),
            'ward': row.get('ward', '').strip(),
            'village': row.get('village', '').strip(),
            'gender': row.get('gender', 'O').strip().upper() or 'O',
            'age_cohort': row.get('age_cohort', 'ADULT').strip().upper() or 'ADULT',
            'value_chain': row.get('value_chain', '').strip(),
            'kiamis_status': row.get('kiamis_status', 'VERIFIED').strip().upper() or 'VERIFIED',
            'intervention_code': row.get('intervention_code', '').strip().upper(),
            'quantity': row.get('quantity') or None,
            'unit': row.get('unit', '').strip(),
            'batch_number': row.get('batch_number', '').strip(),
            'event_date': row.get('event_date') or None,
            'notes': row.get('notes', '').strip(),
        }

        # Call the ingestion service
        profile, event = BeneficiaryIngestionService.register_and_link(data)

        # Return the result expected by import-export
        from import_export.results import RowResult
        result = RowResult()
        result.import_type = RowResult.IMPORT_TYPE_NEW
        result.object_id = str(profile.fubt)
        result.instance = profile
        return result


@admin.register(BeneficiaryProfile)
class BeneficiaryProfileAdmin(ImportExportModelAdmin, ModelAdmin):
    resource_class = BeneficiaryResource
    
    list_display = (
        'fubt', 'county_code', 'ward', 'gender', 'age_cohort',
        'primary_value_chain', 'kiamis_status', 'created_at',
    )
    list_filter = ('county_code', 'gender', 'age_cohort', 'kiamis_status', 'primary_value_chain')
    search_fields = ('fubt', 'ward', 'sub_county')
    readonly_fields = ('fubt', 'created_at', 'updated_at')
    date_hierarchy = 'created_at'
    list_per_page = 50

    fieldsets = (
        ('Identity', {'fields': ('fubt',)}),
        ('Location', {'fields': ('county_code', 'sub_county', 'ward', 'village')}),
        ('Demographics', {'fields': ('gender', 'age_cohort', 'is_vulnerable')}),
        ('Farm Details', {'fields': ('primary_value_chain', 'land_size_acres')}),
        ('KIAMIS', {'fields': ('kiamis_status', 'kiamis_synced_at')}),
        ('Audit', {'fields': ('created_at', 'updated_at')}),
    )