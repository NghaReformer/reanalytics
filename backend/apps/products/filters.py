"""
Filters for Product models
Provides comprehensive filtering including mandatory timestamp filtering
"""

import django_filters
from django.db.models import Q
from .models import Product, ProductCategory


class ProductFilter(django_filters.FilterSet):
    """
    Comprehensive filter for Product model
    Supports catalog filtering and incremental sync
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

    # ===== FOREIGN KEY FILTERS =====
    category = django_filters.NumberFilter()
    category__isnull = django_filters.BooleanFilter(field_name='category', lookup_expr='isnull')

    # ===== CHOICE FIELD FILTERS =====
    product_type = django_filters.ChoiceFilter(choices=Product.PRODUCT_TYPE_CHOICES)
    status = django_filters.ChoiceFilter(choices=Product.STATUS_CHOICES)

    # ===== TEXT FIELD FILTERS =====
    name = django_filters.CharFilter(lookup_expr='icontains')
    slug = django_filters.CharFilter(lookup_expr='iexact')
    certification_provider = django_filters.CharFilter(lookup_expr='icontains')
    certification_code = django_filters.CharFilter(lookup_expr='iexact')
    difficulty_level = django_filters.CharFilter(lookup_expr='iexact')

    # ===== NUMERIC FIELD FILTERS =====
    duration_days = django_filters.NumberFilter()
    duration_days__gte = django_filters.NumberFilter(field_name='duration_days', lookup_expr='gte')
    duration_days__lte = django_filters.NumberFilter(field_name='duration_days', lookup_expr='lte')

    exam_duration_minutes = django_filters.NumberFilter()
    exam_duration_minutes__gte = django_filters.NumberFilter(field_name='exam_duration_minutes', lookup_expr='gte')
    exam_duration_minutes__lte = django_filters.NumberFilter(field_name='exam_duration_minutes', lookup_expr='lte')

    class Meta:
        model = Product
        fields = [
            'category', 'product_type', 'status', 'difficulty_level',
            'certification_provider'
        ]


class ProductCategoryFilter(django_filters.FilterSet):
    """Filter for ProductCategory model"""

    # ===== MANDATORY TIMESTAMP FILTERING =====
    created_at = django_filters.DateTimeFilter()
    created_at__gte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_at__lte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    created_at__range = django_filters.DateTimeFromToRangeFilter(field_name='created_at')

    updated_at = django_filters.DateTimeFilter()
    updated_at__gte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='gte')
    updated_at__lte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='lte')
    updated_at__range = django_filters.DateTimeFromToRangeFilter(field_name='updated_at')

    # ===== FOREIGN KEY FILTERS =====
    parent_category = django_filters.NumberFilter()
    parent_category__isnull = django_filters.BooleanFilter(field_name='parent_category', lookup_expr='isnull')

    # ===== BOOLEAN FIELD FILTERS =====
    is_active = django_filters.BooleanFilter()

    # ===== TEXT FIELD FILTERS =====
    name = django_filters.CharFilter(lookup_expr='icontains')
    slug = django_filters.CharFilter(lookup_expr='iexact')

    # ===== NUMERIC FIELD FILTERS =====
    sort_order = django_filters.NumberFilter()
    sort_order__gte = django_filters.NumberFilter(field_name='sort_order', lookup_expr='gte')
    sort_order__lte = django_filters.NumberFilter(field_name='sort_order', lookup_expr='lte')

    class Meta:
        model = ProductCategory
        fields = ['parent_category', 'is_active']
