"""
Filters for Reports and analytics models
Provides comprehensive filtering including mandatory timestamp filtering
"""

import django_filters
from django.db.models import Q
from .models import FactAgentPerformanceDaily


class FactAgentPerformanceDailyFilter(django_filters.FilterSet):
    """
    Comprehensive filter for FactAgentPerformanceDaily model
    CRITICAL: Supports date-based filtering for reporting and analytics
    """

    # ===== MANDATORY TIMESTAMP FILTERING =====
    created_at = django_filters.DateTimeFilter()
    created_at__gte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_at__lte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    created_at__range = django_filters.DateTimeFromToRangeFilter(field_name='created_at')

    updated_at = django_filters.DateTimeFilter()
    updated_at__gte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='gte')
    updated_at__lte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='lte')
    updated_at__range = django_filters.DateTimeFromToRangeFilter(field_name='updated_at')

    # ===== DATE DIMENSION FILTERS =====
    date = django_filters.DateFilter()
    date__gte = django_filters.DateFilter(field_name='date', lookup_expr='gte')
    date__lte = django_filters.DateFilter(field_name='date', lookup_expr='lte')
    date__gt = django_filters.DateFilter(field_name='date', lookup_expr='gt')
    date__lt = django_filters.DateFilter(field_name='date', lookup_expr='lt')
    date__range = django_filters.DateFromToRangeFilter(field_name='date')

    year = django_filters.NumberFilter()
    year__gte = django_filters.NumberFilter(field_name='year', lookup_expr='gte')
    year__lte = django_filters.NumberFilter(field_name='year', lookup_expr='lte')

    month = django_filters.NumberFilter()
    month__gte = django_filters.NumberFilter(field_name='month', lookup_expr='gte')
    month__lte = django_filters.NumberFilter(field_name='month', lookup_expr='lte')

    quarter = django_filters.NumberFilter()
    week = django_filters.NumberFilter()
    day_of_week = django_filters.NumberFilter()
    day_of_month = django_filters.NumberFilter()
    day_of_year = django_filters.NumberFilter()

    # ===== FOREIGN KEY FILTERS =====
    agent = django_filters.UUIDFilter()
    agent_code = django_filters.CharFilter(lookup_expr='iexact')
    agent_tier_level = django_filters.NumberFilter()

    # ===== SALES METRICS FILTERS =====
    total_sales = django_filters.NumberFilter()
    total_sales__gte = django_filters.NumberFilter(field_name='total_sales', lookup_expr='gte')
    total_sales__lte = django_filters.NumberFilter(field_name='total_sales', lookup_expr='lte')
    total_sales__gt = django_filters.NumberFilter(field_name='total_sales', lookup_expr='gt')
    total_sales__lt = django_filters.NumberFilter(field_name='total_sales', lookup_expr='lt')

    sales_count = django_filters.NumberFilter()
    sales_count__gte = django_filters.NumberFilter(field_name='sales_count', lookup_expr='gte')
    sales_count__lte = django_filters.NumberFilter(field_name='sales_count', lookup_expr='lte')
    sales_count__gt = django_filters.NumberFilter(field_name='sales_count', lookup_expr='gt')

    average_sale_amount = django_filters.NumberFilter()
    average_sale_amount__gte = django_filters.NumberFilter(field_name='average_sale_amount', lookup_expr='gte')
    average_sale_amount__lte = django_filters.NumberFilter(field_name='average_sale_amount', lookup_expr='lte')

    # ===== COMMISSION METRICS FILTERS =====
    total_commissions = django_filters.NumberFilter()
    total_commissions__gte = django_filters.NumberFilter(field_name='total_commissions', lookup_expr='gte')
    total_commissions__lte = django_filters.NumberFilter(field_name='total_commissions', lookup_expr='lte')
    total_commissions__gt = django_filters.NumberFilter(field_name='total_commissions', lookup_expr='gt')

    commission_count = django_filters.NumberFilter()
    commission_count__gte = django_filters.NumberFilter(field_name='commission_count', lookup_expr='gte')
    commission_count__lte = django_filters.NumberFilter(field_name='commission_count', lookup_expr='lte')

    # ===== REFERRAL METRICS FILTERS =====
    new_referrals_count = django_filters.NumberFilter()
    new_referrals_count__gte = django_filters.NumberFilter(field_name='new_referrals_count', lookup_expr='gte')
    new_referrals_count__lte = django_filters.NumberFilter(field_name='new_referrals_count', lookup_expr='lte')

    active_referrals_count = django_filters.NumberFilter()
    active_referrals_count__gte = django_filters.NumberFilter(field_name='active_referrals_count', lookup_expr='gte')
    active_referrals_count__lte = django_filters.NumberFilter(field_name='active_referrals_count', lookup_expr='lte')

    class Meta:
        model = FactAgentPerformanceDaily
        fields = [
            'agent', 'agent_code', 'agent_tier_level', 'year', 'month',
            'quarter', 'week', 'day_of_week'
        ]
