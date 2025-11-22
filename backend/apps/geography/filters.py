"""
Filters for Geography models
Provides comprehensive filtering including mandatory timestamp filtering
"""

import django_filters
from django.db.models import Q
from .models import Country, Region


class CountryFilter(django_filters.FilterSet):
    """
    Filter for Country model
    Supports hierarchical filtering
    """

    # ===== MANDATORY TIMESTAMP FILTERING =====
    created_at = django_filters.DateTimeFilter()
    created_at__gte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_at__lte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    created_at__range = django_filters.DateTimeFromToRangeFilter(field_name='created_at')

    # ===== BOOLEAN FIELD FILTERS =====
    is_active = django_filters.BooleanFilter()

    # ===== TEXT FIELD FILTERS =====
    country_code = django_filters.CharFilter(lookup_expr='iexact')
    country_name = django_filters.CharFilter(lookup_expr='icontains')
    region = django_filters.CharFilter(lookup_expr='icontains')

    class Meta:
        model = Country
        fields = ['country_code', 'is_active', 'region']


class RegionFilter(django_filters.FilterSet):
    """
    Filter for Region model
    Supports hierarchical filtering and location-based queries
    """

    # ===== MANDATORY TIMESTAMP FILTERING =====
    created_at = django_filters.DateTimeFilter()
    created_at__gte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_at__lte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    created_at__range = django_filters.DateTimeFromToRangeFilter(field_name='created_at')

    # ===== FOREIGN KEY FILTERS =====
    country = django_filters.NumberFilter()
    parent_region = django_filters.NumberFilter()
    parent_region__isnull = django_filters.BooleanFilter(field_name='parent_region', lookup_expr='isnull')

    # ===== BOOLEAN FIELD FILTERS =====
    is_active = django_filters.BooleanFilter()

    # ===== TEXT FIELD FILTERS =====
    region_code = django_filters.CharFilter(lookup_expr='iexact')
    region_name = django_filters.CharFilter(lookup_expr='icontains')

    # ===== NUMERIC FIELD FILTERS =====
    region_level = django_filters.NumberFilter()
    region_level__gte = django_filters.NumberFilter(field_name='region_level', lookup_expr='gte')
    region_level__lte = django_filters.NumberFilter(field_name='region_level', lookup_expr='lte')

    class Meta:
        model = Region
        fields = ['country', 'parent_region', 'region_level', 'is_active']
