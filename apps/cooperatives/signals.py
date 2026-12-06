from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import BeneficiaryAffiliation, Organization
from apps.beneficiaries.models import BeneficiaryProfile


@receiver(post_save, sender=BeneficiaryAffiliation)
def recalculate_member_counts(sender, instance, **kwargs):
    """Recalculates dashboard aggregates when membership changes."""
    org = instance.organization
    active_affiliations = org.affiliations.filter(is_active=True, affiliation_type='MEMBER')
    org.member_count = active_affiliations.count()

    # Calculate female/youth from linked profiles
    fubts = active_affiliations.values_list('fubt', flat=True)
    profiles = BeneficiaryProfile.objects.filter(fubt__in=fubts)
    org.female_member_count = profiles.filter(gender='F').count()
    org.youth_member_count = profiles.filter(age_cohort='YOUTH').count()
    org.save(update_fields=['member_count', 'female_member_count', 'youth_member_count'])