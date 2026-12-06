from rest_framework import serializers
from .models import Organization, Leadership, BeneficiaryAffiliation


class LeadershipSerializer(serializers.ModelSerializer):
    class Meta:
        model = Leadership
        fields = [
            'id', 'organization', 'role', 'fubt', 'full_name',
            'phone', 'term_start', 'term_end', 'is_active',
        ]
        read_only_fields = ['id']


class AffiliationSerializer(serializers.ModelSerializer):
    class Meta:
        model = BeneficiaryAffiliation
        fields = [
            'id', 'organization', 'fubt', 'affiliation_type',
            'joined_at', 'is_active', 'shares_held',
        ]
        read_only_fields = ['id']

    def validate_shares_held(self, value):
        if value < 0:
            raise serializers.ValidationError('Shares held cannot be negative.')
        return value


class OrganizationListSerializer(serializers.ModelSerializer):
    # Format the numbers to look like "KES 4.2B" or "KES 85M"
    savings = serializers.SerializerMethodField()
    loans = serializers.SerializerMethodField()

    class Meta:
        model = Organization
        fields = [
            'org_id', 'name', 'org_type', 'county_code', 'ward',
            'status', 'member_count', 'savings', 'loans', 'rating'
        ]
    def _format_currency(self, val):
        val = float(val or 0)
        if val >= 1_000_000_000:
            return f"KES {val / 1_000_000_000:.1f}B"
        elif val >= 1_000_000:
            return f"KES {val / 1_000_000:.1f}M"
        elif val >= 1_000:
            return f"KES {val / 1_000:.0f}K"
        return f"KES {val:.0f}"
    

    def get_savings(self, obj):
        val = float(obj.savings_mobilized)
        if val >= 1_000_000_000:
            return f"KES {val / 1_000_000_000:.1f}B"
        elif val >= 1_000_000:
            return f"KES {val / 1_000_000:.1f}M"
        elif val >= 1_000:
            return f"KES {val / 1_000:.0f}K"
        return f"KES {val:.0f}"

    def get_loans(self, obj):
        val = float(obj.loans_issued)
        if val >= 1_000_000_000:
            return f"KES {val / 1_000_000_000:.1f}B"
        elif val >= 1_000_000:
            return f"KES {val / 1_000_000:.1f}M"
        elif val >= 1_000:
            return f"KES {val / 1_000:.0f}K"
        return f"KES {val:.0f}"


class OrganizationDetailSerializer(serializers.ModelSerializer):
    leadership = LeadershipSerializer(many=True, read_only=True)
    savings = serializers.SerializerMethodField()
    loans = serializers.SerializerMethodField()

    class Meta:
        model = Organization
        fields = '__all__'

    def get_savings(self, obj):
        val = float(obj.savings_mobilized or 0)
        if val >= 1_000_000_000: return f"KES {val / 1_000_000_000:.1f}B"
        if val >= 1_000_000: return f"KES {val / 1_000_000:.1f}M"
        return f"KES {val:.0f}"

    def get_loans(self, obj):
        val = float(obj.loans_issued or 0)
        if val >= 1_000_000_000: return f"KES {val / 1_000_000_000:.1f}B"
        if val >= 1_000_000: return f"KES {val / 1_000_000:.1f}M"
        return f"KES {val:.0f}"