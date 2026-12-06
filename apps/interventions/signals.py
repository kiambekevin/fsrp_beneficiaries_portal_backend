# apps/interventions/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import DeliveryEvent
from apps.traceability.services import TraceabilityService


@receiver(post_save, sender=DeliveryEvent)
def create_traceability_link(sender, instance, created, **kwargs):
    if created:
        TraceabilityService.record_delivery(instance.fubt, instance)



@receiver(post_save, sender=DeliveryEvent)
def on_delivery_created(sender, instance, created, **kwargs):
    """Every new delivery event updates the traceability chain."""
    if created:
        from apps.traceability.services import TraceabilityService
        TraceabilityService.record_delivery(instance.fubt, instance)