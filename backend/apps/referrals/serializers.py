"""
Serializers for referrals app
"""

from rest_framework import serializers
from .models import ReferralClick, ReferralLinkPerformance


class ReferralClickSerializer(serializers.ModelSerializer):
    """Serializer for referral clicks"""

    agent_code = serializers.CharField(source='agent.agent_code', read_only=True)
    agent_name = serializers.SerializerMethodField()
    customer_email = serializers.EmailField(source='customer.email', read_only=True, allow_null=True)
    transaction_number = serializers.CharField(source='transaction.transaction_number', read_only=True, allow_null=True)
    conversion_rate_display = serializers.ReadOnlyField()

    class Meta:
        model = ReferralClick
        fields = [
            'id', 'click_id', 'agent', 'agent_code', 'agent_name',
            'ip_address', 'user_agent', 'referrer',
            'device_type', 'browser', 'browser_version',
            'operating_system', 'os_version',
            'country_code', 'country_name', 'region', 'city',
            'postal_code', 'latitude', 'longitude', 'timezone',
            'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content',
            'landing_page_url', 'landing_page_title',
            'converted', 'converted_at', 'customer', 'customer_email',
            'transaction', 'transaction_number', 'conversion_value',
            'status', 'session_id', 'is_unique_visitor', 'is_bot',
            'time_to_conversion_seconds', 'expires_at', 'ab_test_variant',
            'metadata', 'clicked_at', 'updated_at',
            'conversion_rate_display'
        ]
        read_only_fields = ['id', 'clicked_at', 'updated_at']

    def get_agent_name(self, obj):
        """Get agent full name"""
        if obj.agent and obj.agent.user:
            return obj.agent.user.get_full_name()
        return None


class ReferralClickListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing referral clicks"""

    agent_code = serializers.CharField(source='agent.agent_code', read_only=True)

    class Meta:
        model = ReferralClick
        fields = [
            'id', 'click_id', 'agent', 'agent_code',
            'country_name', 'city', 'device_type',
            'converted', 'conversion_value', 'status',
            'utm_source', 'utm_campaign',
            'clicked_at'
        ]
        read_only_fields = fields


class ReferralLinkPerformanceSerializer(serializers.ModelSerializer):
    """Serializer for referral link performance metrics"""

    agent_code = serializers.CharField(source='agent.agent_code', read_only=True)
    agent_name = serializers.SerializerMethodField()

    class Meta:
        model = ReferralLinkPerformance
        fields = [
            'id', 'agent', 'agent_code', 'agent_name',
            'period_start', 'period_end', 'period_type',
            'total_clicks', 'unique_clicks', 'bot_clicks',
            'total_conversions', 'conversion_rate',
            'total_conversion_value', 'average_conversion_value',
            'average_time_to_conversion_seconds',
            'top_countries', 'top_cities',
            'top_utm_sources', 'top_utm_campaigns',
            'device_breakdown',
            'calculated_at'
        ]
        read_only_fields = fields

    def get_agent_name(self, obj):
        """Get agent full name"""
        if obj.agent and obj.agent.user:
            return obj.agent.user.get_full_name()
        return None
