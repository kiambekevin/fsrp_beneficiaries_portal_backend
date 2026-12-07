from django.db import models
from apps.core.models import TimeStampedModel

class BeneficiaryProfile(TimeStampedModel):
    """
    Pseudonymized beneficiary. All PII lives in identity_vault.
    This table is used for analytics, filters, and dashboards.
    """
    GENDER_CHOICES = (('M', 'Male'), ('F', 'Female'), ('O', 'Other'))
    AGE_COHORTS = (
        ('YOUTH', 'Youth (18-35)'),
        ('ADULT', 'Adult (36-59)'),
        ('SENIOR', 'Senior (60+)'),
    )
    KYC_STATUS = (
        ('PENDING', 'Pending'),
        ('VERIFIED', 'Verified'),
        ('REJECTED', 'Rejected'),
    )

    fubt = models.CharField(max_length=64, unique=True, db_index=True)
    county_code = models.CharField(max_length=10, db_index=True)
    sub_county = models.CharField(max_length=100, blank=True)
    ward = models.CharField(max_length=100, blank=True, db_index=True)
    village = models.CharField(max_length=100, blank=True)
    
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, blank=True)
    age_cohort = models.CharField(max_length=10, choices=AGE_COHORTS, blank=True)
    is_vulnerable = models.BooleanField(default=False)

    primary_value_chain = models.CharField(max_length=450, blank=True, db_index=True)
    land_size_acres = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)

    kiamis_status = models.CharField(max_length=20, choices=KYC_STATUS, default='PENDING')
    kiamis_synced_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['county_code', 'ward']),
            models.Index(fields=['primary_value_chain', 'age_cohort']),
        ]

    def __str__(self):
        return self.fubt
