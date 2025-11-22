"""
Filters for Subscription models
Provides comprehensive filtering including mandatory timestamp filtering
"""

import django_filters
from django.db.models import Q
from .models import Subscription


class SubscriptionFilter(django_filters.FilterSet):
    """
    Comprehensive filter for Subscription model
    CRITICAL: Supports active state tracking and incremental sync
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

    # Start date filters
    start_date = django_filters.DateFilter()
    start_date__gte = django_filters.DateFilter(field_name='start_date', lookup_expr='gte')
    start_date__lte = django_filters.DateFilter(field_name='start_date', lookup_expr='lte')
    start_date__range = django_filters.DateFromToRangeFilter(field_name='start_date')

    # End date filters
    end_date = django_filters.DateFilter()
    end_date__gte = django_filters.DateFilter(field_name='end_date', lookup_expr='gte')
    end_date__lte = django_filters.DateFilter(field_name='end_date', lookup_expr='lte')
    end_date__isnull = django_filters.BooleanFilter(field_name='end_date', lookup_expr='isnull')
    end_date__range = django_filters.DateFromToRangeFilter(field_name='end_date')

    # Next billing date filters
    next_billing_date = django_filters.DateFilter()
    next_billing_date__gte = django_filters.DateFilter(field_name='next_billing_date', lookup_expr='gte')
    next_billing_date__lte = django_filters.DateFilter(field_name='next_billing_date', lookup_expr='lte')
    next_billing_date__isnull = django_filters.BooleanFilter(field_name='next_billing_date', lookup_expr='isnull')

    # Last billing date filters
    last_billing_date = django_filters.DateFilter()
    last_billing_date__gte = django_filters.DateFilter(field_name='last_billing_date', lookup_expr='gte')
    last_billing_date__lte = django_filters.DateFilter(field_name='last_billing_date', lookup_expr='lte')
    last_billing_date__isnull = django_filters.BooleanFilter(field_name='last_billing_date', lookup_expr='isnull')

    # Trial end date filters
    trial_end_date = django_filters.DateFilter()
    trial_end_date__gte = django_filters.DateFilter(field_name='trial_end_date', lookup_expr='gte')
    trial_end_date__lte = django_filters.DateFilter(field_name='trial_end_date', lookup_expr='lte')
    trial_end_date__isnull = django_filters.BooleanFilter(field_name='trial_end_date', lookup_expr='isnull')

    # Cancelled at filters
    cancelled_at = django_filters.DateTimeFilter()
    cancelled_at__gte = django_filters.DateTimeFilter(field_name='cancelled_at', lookup_expr='gte')
    cancelled_at__lte = django_filters.DateTimeFilter(field_name='cancelled_at', lookup_expr='lte')
    cancelled_at__isnull = django_filters.BooleanFilter(field_name='cancelled_at', lookup_expr='isnull')

    # ===== FOREIGN KEY FILTERS =====
    customer = django_filters.UUIDFilter()
    user = django_filters.UUIDFilter()
    user__isnull = django_filters.BooleanFilter(field_name='user', lookup_expr='isnull')
    product = django_filters.UUIDFilter()
    product_price = django_filters.UUIDFilter()
    product_price__isnull = django_filters.BooleanFilter(field_name='product_price', lookup_expr='isnull')
    cancelled_by = django_filters.UUIDFilter()
    cancelled_by__isnull = django_filters.BooleanFilter(field_name='cancelled_by', lookup_expr='isnull')

    # ===== CHOICE FIELD FILTERS =====
    status = django_filters.ChoiceFilter(choices=Subscription.STATUS_CHOICES)
    billing_period = django_filters.ChoiceFilter(choices=Subscription.BILLING_PERIOD_CHOICES)
    cancellation_reason = django_filters.ChoiceFilter(choices=Subscription.CANCELLATION_REASON_CHOICES)

    # ===== BOOLEAN FIELD FILTERS =====
    is_trial = django_filters.BooleanFilter()
    auto_renew = django_filters.BooleanFilter()

    # ===== TEXT FIELD FILTERS =====
    subscription_number = django_filters.CharFilter(lookup_expr='iexact')
    subscription_number__contains = django_filters.CharFilter(field_name='subscription_number', lookup_expr='icontains')
    stripe_subscription_id = django_filters.CharFilter(lookup_expr='iexact')
    paypal_subscription_id = django_filters.CharFilter(lookup_expr='iexact')
    currency = django_filters.CharFilter(lookup_expr='iexact')

    # ===== NUMERIC FIELD FILTERS =====
    price = django_filters.NumberFilter()
    price__gte = django_filters.NumberFilter(field_name='price', lookup_expr='gte')
    price__lte = django_filters.NumberFilter(field_name='price', lookup_expr='lte')
    price__gt = django_filters.NumberFilter(field_name='price', lookup_expr='gt')
    price__lt = django_filters.NumberFilter(field_name='price', lookup_expr='lt')
    price__range = django_filters.RangeFilter(field_name='price')

    quantity = django_filters.NumberFilter()
    quantity__gte = django_filters.NumberFilter(field_name='quantity', lookup_expr='gte')
    quantity__lte = django_filters.NumberFilter(field_name='quantity', lookup_expr='lte')

    trial_days = django_filters.NumberFilter()
    billing_cycle_days = django_filters.NumberFilter()

    class Meta:
        model = Subscription
        fields = [
            'customer', 'user', 'product', 'product_price', 'status',
            'billing_period', 'is_trial', 'auto_renew', 'currency',
            'cancellation_reason'
        ]
