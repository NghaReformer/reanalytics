"""
Filters for Referral tracking models
Provides comprehensive filtering including mandatory timestamp filtering
"""

import django_filters
from django.db.models import Q
from .models import ReferralClick, ReferralConversion


class ReferralClickFilter(django_filters.FilterSet):
    """
    Comprehensive filter for ReferralClick model
    Supports tracking filtering and incremental sync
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

    # Converted at filters
    converted_at = django_filters.DateTimeFilter()
    converted_at__gte = django_filters.DateTimeFilter(field_name='converted_at', lookup_expr='gte')
    converted_at__lte = django_filters.DateTimeFilter(field_name='converted_at', lookup_expr='lte')
    converted_at__isnull = django_filters.BooleanFilter(field_name='converted_at', lookup_expr='isnull')

    # Expired at filters
    expires_at = django_filters.DateTimeFilter()
    expires_at__gte = django_filters.DateTimeFilter(field_name='expires_at', lookup_expr='gte')
    expires_at__lte = django_filters.DateTimeFilter(field_name='expires_at', lookup_expr='lte')

    # ===== FOREIGN KEY FILTERS =====
    agent = django_filters.UUIDFilter()
    country = django_filters.NumberFilter()
    country__isnull = django_filters.BooleanFilter(field_name='country', lookup_expr='isnull')

    # ===== CHOICE FIELD FILTERS =====
    status = django_filters.ChoiceFilter(choices=ReferralClick.STATUS_CHOICES)
    device_type = django_filters.ChoiceFilter(choices=ReferralClick.DEVICE_TYPE_CHOICES)

    # ===== TEXT FIELD FILTERS =====
    click_id = django_filters.CharFilter(lookup_expr='iexact')
    ip_address = django_filters.CharFilter(lookup_expr='iexact')
    browser = django_filters.CharFilter(lookup_expr='icontains')
    os = django_filters.CharFilter(lookup_expr='icontains')
    city = django_filters.CharFilter(lookup_expr='icontains')
    utm_source = django_filters.CharFilter(lookup_expr='icontains')
    utm_medium = django_filters.CharFilter(lookup_expr='icontains')
    utm_campaign = django_filters.CharFilter(lookup_expr='icontains')
    landing_page = django_filters.CharFilter(lookup_expr='icontains')

    class Meta:
        model = ReferralClick
        fields = [
            'agent', 'status', 'device_type', 'country', 'utm_source',
            'utm_medium', 'utm_campaign'
        ]


class ReferralConversionFilter(django_filters.FilterSet):
    """Filter for ReferralConversion model"""

    # ===== MANDATORY TIMESTAMP FILTERING =====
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

    # Conversion date filters
    conversion_date = django_filters.DateTimeFilter()
    conversion_date__gte = django_filters.DateTimeFilter(field_name='conversion_date', lookup_expr='gte')
    conversion_date__lte = django_filters.DateTimeFilter(field_name='conversion_date', lookup_expr='lte')

    # ===== FOREIGN KEY FILTERS =====
    agent = django_filters.UUIDFilter()
    click = django_filters.UUIDFilter()
    click__isnull = django_filters.BooleanFilter(field_name='click', lookup_expr='isnull')
    customer = django_filters.UUIDFilter()
    customer__isnull = django_filters.BooleanFilter(field_name='customer', lookup_expr='isnull')
    transaction = django_filters.UUIDFilter()
    transaction__isnull = django_filters.BooleanFilter(field_name='transaction', lookup_expr='isnull')

    # ===== CHOICE FIELD FILTERS =====
    conversion_type = django_filters.CharFilter(lookup_expr='iexact')

    # ===== TEXT FIELD FILTERS =====
    conversion_id = django_filters.CharFilter(lookup_expr='iexact')

    # ===== NUMERIC FIELD FILTERS =====
    conversion_value = django_filters.NumberFilter()
    conversion_value__gte = django_filters.NumberFilter(field_name='conversion_value', lookup_expr='gte')
    conversion_value__lte = django_filters.NumberFilter(field_name='conversion_value', lookup_expr='lte')

    class Meta:
        model = ReferralConversion
        fields = [
            'agent', 'click', 'customer', 'transaction', 'conversion_type'
        ]
