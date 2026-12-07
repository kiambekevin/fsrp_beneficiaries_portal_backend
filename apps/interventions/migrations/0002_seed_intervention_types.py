from django.db import migrations


INTERVENTIONS = [
    ('KIAMIS_REGISTRATION', 'KIAMIS Farmer Registration', 'beneficiaries', 'KIAMIS_API'),
    ('DCAS_ADVISORY', 'DCAS Climate Advisory', 'advisories', 'KALRO_DCAS_API'),
    ('LIVESTOCK_VACCINATION', 'Livestock Vaccination', 'interventions', 'MOALD_KADIC_API'),
    ('SOIL_SAMPLING', 'Soil Sampling', 'interventions', 'KALRO'),
    ('FERTILIZER_RECOMMENDATION', 'Fertilizer Recommendation', 'interventions', 'KALRO_SOIL_API'),
    ('APMS_LINKAGE', 'APMS (Agripreneur Management System)', 'agtechs', 'BUSINESS_ACCELERATOR_API'),
    ('PMIS_TRACKED', 'PMIS Tracked', 'interventions', 'NPCU_PMIS_API'),
    ('MARKET_LINKAGE', 'Market Linkage', 'interventions', 'FIELD_OFFICER'),
    ('FLID_ENROLLED', 'FLID Enrollment', 'interventions', 'FIELD_OFFICER'),
    ('CIG_MEMBERSHIP', 'CIG Membership', 'cooperatives', 'FARMER_MOBILIZATION_TOOL'),
    ('FPO_LINKAGE', 'FPO Linked', 'cooperatives', 'VENDOR'),
    ('SACCO_LINKAGE', 'SACCO Member', 'cooperatives', 'VENDOR'),
    ('AGTECHS', 'OMFP Pathway 2', 'agtechs', 'OMFP_API'),
    ('E_EXTENSION', 'e-Extension Service', 'interventions', 'KALRO_E_EXTENSION_API'),
    ('TIMP_ADOPTED', 'Digitized TIMP Adopted', 'interventions', 'KALRO_TIMPS_API'),
    ('CALL_CENTER', 'Call Center Linked', 'callcenter', 'KALRO_CALL_CENTER_API'),
    ('FERTILIZER_SUBSIDY', 'Fertilizer Subsidy', 'interventions', 'MOALD_KADIC_API'),
]



def seed_intervention_types(apps, schema_editor):
    InterventionType = apps.get_model('interventions', 'InterventionType')
    for code, name, owner_app, data_source in INTERVENTIONS:
        InterventionType.objects.update_or_create(
            code=code,
            defaults={
                'name': name,
                'owner_app': owner_app,
                'data_source_system': data_source,
                'requires_consent': True,
                'is_active': True,
            }
        )


def unseed_intervention_types(apps, schema_editor):
    InterventionType = apps.get_model('interventions', 'InterventionType')
    InterventionType.objects.filter(code__in=[i[0] for i in INTERVENTIONS]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('interventions', '0001_initial'),  # adjust to your latest migration
    ]
    operations = [
        migrations.RunPython(seed_intervention_types, unseed_intervention_types),
    ]
