from django.db import models
from apps.core.models import TimeStampedModel


class TraceabilityLink(TimeStampedModel):
    """
    Records a link between a beneficiary and any other entity
    (intervention, org, agtech, advisory). Enables full chain-of-custody.
    """
    LINK_TYPES = (
        ('DELIVERY', 'Intervention Delivered'),
        ('MEMBERSHIP', 'Organization Membership'),
        ('ENGAGEMENT', 'Agtech Engagement'),
        ('ADVISORY', 'Advisory Received'),
        ('REFERRAL', 'Referral to Service'),
    )

    fubt = models.CharField(max_length=64, db_index=True)
    link_type = models.CharField(max_length=20, choices=LINK_TYPES)
    source_app = models.CharField(max_length=50)  # interventions, advisories, agtechs
    source_ref = models.CharField(max_length=100, db_index=True)  # UUID of source record
    target_ref = models.CharField(max_length=100, blank=True)  # e.g., org_id
    metadata = models.JSONField(default=dict)
    occurred_at = models.DateTimeField(db_index=True)

    class Meta:
        ordering = ['-occurred_at']
        indexes = [models.Index(fields=['fubt', 'link_type'])]


class TraceabilityChain(TimeStampedModel):
    """
    A high-level view aggregating all links for a beneficiary
    into a single timeline. Materialized for performance.
    """
    fubt = models.CharField(max_length=64, unique=True, db_index=True)
    total_interventions = models.IntegerField(default=0)
    first_intervention_date = models.DateField(null=True, blank=True)
    last_intervention_date = models.DateField(null=True, blank=True)
    organizations = models.JSONField(default=list)  # list of org_ids
    agtechs = models.JSONField(default=list)
    last_updated = models.DateTimeField(auto_now=True)