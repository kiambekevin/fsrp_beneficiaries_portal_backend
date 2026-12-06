from django.db import models
from apps.core.models import TimeStampedModel


class Organization(TimeStampedModel):
    ORG_TYPES = (
        ('SACCO', 'SACCO'),
        ('FPO', 'Farmer Producer Organization'),
        ('CIG', 'Common Interest Group'),
        ('VMG', 'Vulnerable/Marginalized Group'),
        ('AGRI_HUB', 'Agripreneur Hub'),
    )
    STATUS = (
        ('ACTIVE', 'Active'),
        ('PENDING', 'Pending'),
        ('INACTIVE', 'Inactive'),
    )

    org_id = models.CharField(max_length=50, unique=True, db_index=True)
    name = models.CharField(max_length=255)
    org_type = models.CharField(max_length=20, choices=ORG_TYPES)
    county_code = models.CharField(max_length=10, db_index=True)
    sub_county = models.CharField(max_length=100, blank=True)
    ward = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    registration_number = models.CharField(max_length=100, blank=True)
    
    status = models.CharField(max_length=20, choices=STATUS, default='ACTIVE')
    registration_date = models.DateField(null=True, blank=True)
    
    member_count = models.IntegerField(default=0)
    female_member_count = models.IntegerField(default=0)
    youth_member_count = models.IntegerField(default=0)
    
    # --- NEW FIELDS ---
    savings_mobilized = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    loans_issued = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    rating = models.CharField(max_length=5, default='B')  # A+, A, B+, B, C
    # -------------------
    
    data_source = models.CharField(max_length=50, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.org_id} - {self.name}"
    


class Leadership(TimeStampedModel):
    ROLES = (
        ('CHAIRPERSON', 'Chairperson'),
        ('TREASURER', 'Treasurer'),
        ('SECRETARY', 'Secretary'),
        ('MANAGER', 'Manager'),
    )

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='leadership')
    role = models.CharField(max_length=20, choices=ROLES)
    fubt = models.CharField(max_length=64)  # linked farmer
    full_name = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    term_start = models.DateField(null=True, blank=True)
    term_end = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)


class BeneficiaryAffiliation(TimeStampedModel):
    """
    Many-to-many membership linking beneficiaries to organizations.
    """
    AFFILIATION_TYPES = (
        ('MEMBER', 'Member'),
        ('SHAREHOLDER', 'Shareholder'),
        ('SUPPLIER', 'Supplier'),
        ('BOARD', 'Board Member'),
    )

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='affiliations')
    fubt = models.CharField(max_length=64, db_index=True)
    affiliation_type = models.CharField(max_length=20, choices=AFFILIATION_TYPES, default='MEMBER')
    joined_at = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    shares_held = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        unique_together = ('organization', 'fubt', 'affiliation_type')