# apps/analytics/services.py
from django.db.models import Count, Sum, Q
from django.db.models.functions import TruncMonth
from django.utils import timezone
from apps.core.privacy import k_anonymity_suppress
from apps.beneficiaries.models import BeneficiaryProfile
from apps.interventions.models import DeliveryEvent
from apps.cooperatives.models import Organization
from .models import DashboardSnapshot, MapAggregation
import logging

logger = logging.getLogger(__name__)

K_ANONYMITY_THRESHOLD = 5


class AnalyticsEngine:
    @staticmethod
    def compute_national_kpis() -> dict:
        total_beneficiaries = BeneficiaryProfile.objects.count()
        service_reach = DeliveryEvent.objects.filter(status='DELIVERED').values('fubt').distinct().count()
        
        female_count = BeneficiaryProfile.objects.filter(gender='F').count()
        male_count = BeneficiaryProfile.objects.filter(gender='M').count()

        return {
            'total_beneficiaries': k_anonymity_suppress(total_beneficiaries),
            'service_reach': k_anonymity_suppress(service_reach),
            'coverage_percentage': round((service_reach / total_beneficiaries * 100), 1) if total_beneficiaries else 0,
            'gender_split': {
                'female': female_count,
                'male': male_count,
            },
            'updated_at': timezone.now().isoformat(),
        }

    @staticmethod
    def compute_county_kpis(county_code: str) -> dict:
        qs_ben = BeneficiaryProfile.objects.filter(county_code=county_code)
        qs_del = DeliveryEvent.objects.filter(county_code=county_code, status='DELIVERED')

        total = qs_ben.count()
        reached = qs_del.values('fubt').distinct().count()

        return {
            'county_code': county_code,
            'total_beneficiaries': k_anonymity_suppress(total),
            'service_reach': k_anonymity_suppress(reached),
            'female_count': k_anonymity_suppress(qs_ben.filter(gender='F').count()),
            'youth_count': k_anonymity_suppress(qs_ben.filter(age_cohort='YOUTH').count()),
            'coverage_percentage': round((reached / total * 100), 1) if total else 0,
        }

    @staticmethod
    def compute_intervention_kpis() -> dict:
        results = []
        agg = (
            DeliveryEvent.objects
            .filter(status='DELIVERED')
            .values('intervention_type__code', 'intervention_type__name')
            .annotate(
                unique_farmers=Count('fubt', distinct=True),
                total_events=Count('id'),
            )
            .order_by('-unique_farmers')
        )
        for row in agg:
            results.append({
                'intervention_code': row['intervention_type__code'],
                'intervention_name': row['intervention_type__name'],
                'unique_farmers': k_anonymity_suppress(row['unique_farmers']),
                'total_events': row['total_events'],
            })
        return {'interventions': results}

    @staticmethod
    def compute_trend(months: int = 6) -> list:
        agg = (
            DeliveryEvent.objects
            .filter(status='DELIVERED')
            .annotate(month=TruncMonth('event_date'))
            .values('month')
            .annotate(count=Count('id'))
            .order_by('-month')
        )
        latest_agg = list(agg[:months])
        latest_agg.reverse()

        trend_data = []
        for row in latest_agg:
            if row['month']:
                trend_data.append({
                    'month': row['month'].strftime('%b %Y'),
                    'count': row['count']
                })
        return trend_data

    @staticmethod
    def compute_cooperative_kpis() -> dict:
        """Aggregates SACCO/FPO statistics and trends."""
        agg = Organization.objects.aggregate(
            total_saccos=Count('id', filter=Q(org_type='SACCO')),
            total_fpos=Count('id', filter=Q(org_type='FPO')),
            total_members=Sum('member_count'),
            total_savings=Sum('savings_mobilized'),
        )

        savings_val = float(agg['total_savings'] or 0)
        if savings_val >= 1_000_000_000:
            savings_str = f"KES {savings_val / 1_000_000_000:.1f}B"
        elif savings_val >= 1_000_000:
            savings_str = f"KES {savings_val / 1_000_000:.1f}M"
        else:
            savings_str = f"KES {savings_val:,.0f}"

        # Compute trends by month
        trend_agg = (
            Organization.objects
            .annotate(month=TruncMonth('created_at'))
            .values('month', 'org_type')
            .annotate(count=Count('id'))
            .order_by('-month')
        )
        
        latest_trends = list(trend_agg[:24]) # Last 2 years of data points
        latest_trends.reverse()

        trends = {}
        for row in latest_trends:
            if not row['month']: continue
            month_str = row['month'].strftime('%b %Y')
            if month_str not in trends:
                trends[month_str] = {'month': month_str, 'sacco': 0, 'fpo': 0}
            
            if row['org_type'] == 'SACCO':
                trends[month_str]['sacco'] += row['count']
            elif row['org_type'] == 'FPO':
                trends[month_str]['fpo'] += row['count']

        return {
            'kpis': {
                'total_saccos': agg['total_saccos'] or 0,
                'total_fpos': agg['total_fpos'] or 0,
                'total_members': agg['total_members'] or 0,
                'total_savings': savings_str,
            },
            'trends': list(trends.values())
        }

    @classmethod
    def refresh_all_snapshots(cls):
        """Entry point | called by the nightly Celery beat task or manually."""
        
        # 1. National KPIs
        DashboardSnapshot.objects.update_or_create(
            snapshot_type='NATIONAL_KPI', county_code='',
            defaults={'payload': cls.compute_national_kpis()}
        )

        # 2. Intervention KPIs
        DashboardSnapshot.objects.update_or_create(
            snapshot_type='INTERVENTION_KPI', county_code='',
            defaults={'payload': cls.compute_intervention_kpis()}
        )

        # 3. Trend Data
        DashboardSnapshot.objects.update_or_create(
            snapshot_type='TREND', county_code='',
            defaults={'payload': {'trend': cls.compute_trend()}}
        )
        
        # 4. Cooperative KPIs
        DashboardSnapshot.objects.update_or_create(
            snapshot_type='COOPERATIVE_KPI', county_code='',
            defaults={'payload': cls.compute_cooperative_kpis()}
        )

        # 5. Per-County KPIs
        counties = BeneficiaryProfile.objects.values_list('county_code', flat=True).distinct()
        for code in counties:
            if code:
                DashboardSnapshot.objects.update_or_create(
                    snapshot_type='COUNTY_KPI', county_code=code,
                    defaults={'payload': cls.compute_county_kpis(code)}
                )
        
        logger.info("All snapshots refreshed successfully.")


class MapAggregationEngine:
    @staticmethod
    def rebuild_map_data():
        """Aggregates beneficiary counts per county, suppressing small counts."""
        MapAggregation.objects.all().delete()
        
        rows = (
            BeneficiaryProfile.objects
            .values('county_code')
            .annotate(count=Count('id'))
        )
        
        for r in rows:
            suppressed = r['count'] < K_ANONYMITY_THRESHOLD
            MapAggregation.objects.create(
                county_code=r['county_code'],
                ward='',
                beneficiary_count=r['count'] if not suppressed else 0,
                is_suppressed=suppressed,
            )
        
        logger.info(f"Map aggregations rebuilt for {len(rows)} counties.")