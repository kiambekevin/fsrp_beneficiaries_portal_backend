from django.utils import timezone
from .models import TraceabilityLink, TraceabilityChain
from apps.interventions.models import DeliveryEvent


class TraceabilityService:
    @staticmethod
    def record_delivery(fubt: str, event: DeliveryEvent):
        TraceabilityLink.objects.create(
            fubt=fubt,
            link_type='DELIVERY',
            source_app='interventions',
            source_ref=str(event.id),
            metadata={
                'intervention_type': event.intervention_type.code,
                'county': event.county_code,
                'ward': event.ward,
            },
            occurred_at=timezone.make_aware(
                timezone.datetime.combine(event.event_date, timezone.datetime.min.time())
            )
        )
        TraceabilityService.rebuild_chain(fubt)

    @staticmethod
    def rebuild_chain(fubt: str):
        links = TraceabilityLink.objects.filter(fubt=fubt)
        deliveries = links.filter(link_type='DELIVERY')

        delivery_dates = [
            l.occurred_at.date() for l in deliveries if l.occurred_at
        ]

        TraceabilityChain.objects.update_or_create(
            fubt=fubt,
            defaults={
                'total_interventions': deliveries.count(),
                'first_intervention_date': min(delivery_dates) if delivery_dates else None,
                'last_intervention_date': max(delivery_dates) if delivery_dates else None,
                'organizations': list(
                    links.filter(link_type='MEMBERSHIP')
                    .values_list('target_ref', flat=True).distinct()
                ),
                'agtechs': list(
                    links.filter(link_type='ENGAGEMENT')
                    .values_list('target_ref', flat=True).distinct()
                ),
            }
        )

    @staticmethod
    def get_full_timeline(fubt: str) -> list:
        return list(
            TraceabilityLink.objects.filter(fubt=fubt)
            .order_by('-occurred_at')
            .values('link_type', 'source_app', 'source_ref', 'metadata', 'occurred_at')
        )