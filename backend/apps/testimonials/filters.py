"""
Filters for Testimonial models
Provides comprehensive filtering including mandatory timestamp filtering
"""

import django_filters
from django.db.models import Q
from .models import Testimonial


class TestimonialFilter(django_filters.FilterSet):
    """
    Comprehensive filter for Testimonial model
    Supports status filtering and incremental sync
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

    # Published at filters
    published_at = django_filters.DateTimeFilter()
    published_at__gte = django_filters.DateTimeFilter(field_name='published_at', lookup_expr='gte')
    published_at__lte = django_filters.DateTimeFilter(field_name='published_at', lookup_expr='lte')
    published_at__isnull = django_filters.BooleanFilter(field_name='published_at', lookup_expr='isnull')

    # Approved at filters
    approved_at = django_filters.DateTimeFilter()
    approved_at__gte = django_filters.DateTimeFilter(field_name='approved_at', lookup_expr='gte')
    approved_at__lte = django_filters.DateTimeFilter(field_name='approved_at', lookup_expr='lte')
    approved_at__isnull = django_filters.BooleanFilter(field_name='approved_at', lookup_expr='isnull')

    # ===== FOREIGN KEY FILTERS =====
    customer = django_filters.UUIDFilter()
    user = django_filters.UUIDFilter()
    user__isnull = django_filters.BooleanFilter(field_name='user', lookup_expr='isnull')
    product = django_filters.UUIDFilter()
    product__isnull = django_filters.BooleanFilter(field_name='product', lookup_expr='isnull')
    transaction = django_filters.UUIDFilter()
    transaction__isnull = django_filters.BooleanFilter(field_name='transaction', lookup_expr='isnull')
    approved_by = django_filters.UUIDFilter()
    approved_by__isnull = django_filters.BooleanFilter(field_name='approved_by', lookup_expr='isnull')
    published_by = django_filters.UUIDFilter()
    published_by__isnull = django_filters.BooleanFilter(field_name='published_by', lookup_expr='isnull')

    # ===== CHOICE FIELD FILTERS =====
    status = django_filters.ChoiceFilter(choices=Testimonial.STATUS_CHOICES)
    testimonial_type = django_filters.ChoiceFilter(choices=Testimonial.TESTIMONIAL_TYPE_CHOICES)

    # ===== BOOLEAN FIELD FILTERS =====
    is_featured = django_filters.BooleanFilter()
    is_verified = django_filters.BooleanFilter()
    allow_public_display = django_filters.BooleanFilter()

    # ===== TEXT FIELD FILTERS =====
    testimonial_number = django_filters.CharFilter(lookup_expr='iexact')
    testimonial_number__contains = django_filters.CharFilter(field_name='testimonial_number', lookup_expr='icontains')

    # ===== NUMERIC FIELD FILTERS =====
    rating = django_filters.NumberFilter()
    rating__gte = django_filters.NumberFilter(field_name='rating', lookup_expr='gte')
    rating__lte = django_filters.NumberFilter(field_name='rating', lookup_expr='lte')

    class Meta:
        model = Testimonial
        fields = [
            'customer', 'user', 'product', 'transaction', 'status',
            'testimonial_type', 'is_featured', 'is_verified', 'allow_public_display',
            'approved_by', 'published_by'
        ]
