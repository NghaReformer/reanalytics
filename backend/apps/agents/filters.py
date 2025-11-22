"""
Filters for Agent models
Provides comprehensive filtering including mandatory timestamp filtering
"""

import django_filters
from django.db.models import Q
from .models import Agent, AgentRelationship


class AgentFilter(django_filters.FilterSet):
    """
    Comprehensive filter for Agent model
    Supports hierarchical filtering and incremental sync
    """

    # ===== MANDATORY TIMESTAMP FILTERING =====
    # Created at filters
    created_at = django_filters.DateTimeFilter()
    created_at__gte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_at__lte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    created_at__gt = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gt')
    created_at__lt = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lt')
    created_at__range = django_filters.DateTimeFromToRangeFilter(field_name='created_at')

    # Updated at filters
    updated_at = django_filters.DateTimeFilter()
    updated_at__gte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='gte')
    updated_at__lte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='lte')
    updated_at__gt = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='gt')
    updated_at__lt = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='lt')
    updated_at__range = django_filters.DateTimeFromToRangeFilter(field_name='updated_at')

    # Verified at filters
    verified_at = django_filters.DateTimeFilter()
    verified_at__gte = django_filters.DateTimeFilter(field_name='verified_at', lookup_expr='gte')
    verified_at__lte = django_filters.DateTimeFilter(field_name='verified_at', lookup_expr='lte')
    verified_at__isnull = django_filters.BooleanFilter(field_name='verified_at', lookup_expr='isnull')

    # Approved at filters
    approved_at = django_filters.DateTimeFilter()
    approved_at__gte = django_filters.DateTimeFilter(field_name='approved_at', lookup_expr='gte')
    approved_at__lte = django_filters.DateTimeFilter(field_name='approved_at', lookup_expr='lte')
    approved_at__isnull = django_filters.BooleanFilter(field_name='approved_at', lookup_expr='isnull')

    # ===== FOREIGN KEY FILTERS (HIERARCHICAL) =====
    user = django_filters.UUIDFilter()
    parent_agent = django_filters.UUIDFilter()
    parent_agent__isnull = django_filters.BooleanFilter(field_name='parent_agent', lookup_expr='isnull')
    country = django_filters.UUIDFilter()
    region = django_filters.UUIDFilter()
    verified_by = django_filters.UUIDFilter()
    verified_by__isnull = django_filters.BooleanFilter(field_name='verified_by', lookup_expr='isnull')
    approved_by = django_filters.UUIDFilter()
    approved_by__isnull = django_filters.BooleanFilter(field_name='approved_by', lookup_expr='isnull')

    # ===== CHOICE FIELD FILTERS =====
    status = django_filters.ChoiceFilter(choices=Agent.STATUS_CHOICES)
    verification_status = django_filters.ChoiceFilter(choices=Agent.VERIFICATION_STATUS_CHOICES)

    # ===== TEXT FIELD FILTERS =====
    agent_code = django_filters.CharFilter(lookup_expr='iexact')
    agent_code__contains = django_filters.CharFilter(field_name='agent_code', lookup_expr='icontains')
    email = django_filters.CharFilter(lookup_expr='icontains')
    first_name = django_filters.CharFilter(lookup_expr='icontains')
    last_name = django_filters.CharFilter(lookup_expr='icontains')
    phone = django_filters.CharFilter(lookup_expr='icontains')
    city = django_filters.CharFilter(lookup_expr='icontains')
    referral_link_slug = django_filters.CharFilter(lookup_expr='iexact')
    payment_method = django_filters.CharFilter(lookup_expr='icontains')
    tax_country = django_filters.CharFilter(lookup_expr='iexact')

    # ===== NUMERIC FIELD FILTERS =====
    tier_level = django_filters.NumberFilter()
    tier_level__gte = django_filters.NumberFilter(field_name='tier_level', lookup_expr='gte')
    tier_level__lte = django_filters.NumberFilter(field_name='tier_level', lookup_expr='lte')

    class Meta:
        model = Agent
        fields = [
            'status', 'verification_status', 'tier_level', 'country', 'region',
            'parent_agent', 'payment_method', 'tax_country'
        ]


class AgentRelationshipFilter(django_filters.FilterSet):
    """Filter for AgentRelationship model"""

    # ===== MANDATORY TIMESTAMP FILTERING =====
    established_at = django_filters.DateTimeFilter()
    established_at__gte = django_filters.DateTimeFilter(field_name='established_at', lookup_expr='gte')
    established_at__lte = django_filters.DateTimeFilter(field_name='established_at', lookup_expr='lte')
    established_at__range = django_filters.DateTimeFromToRangeFilter(field_name='established_at')

    # ===== FOREIGN KEY FILTERS =====
    agent = django_filters.UUIDFilter()
    parent_agent = django_filters.UUIDFilter()

    # ===== NUMERIC FIELD FILTERS =====
    level = django_filters.NumberFilter()
    level__gte = django_filters.NumberFilter(field_name='level', lookup_expr='gte')
    level__lte = django_filters.NumberFilter(field_name='level', lookup_expr='lte')

    class Meta:
        model = AgentRelationship
        fields = ['agent', 'parent_agent', 'level']
