"""
Filters for Transaction models
Provides comprehensive filtering including mandatory timestamp filtering
"""

import django_filters
from django.db.models import Q
from .models import Transaction


class TransactionFilter(django_filters.FilterSet):
    """
    Comprehensive filter for Transaction model
    CRITICAL: Includes timestamp filtering for incremental sync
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

    # Completed at filters
    completed_at = django_filters.DateTimeFilter()
    completed_at__gte = django_filters.DateTimeFilter(field_name='completed_at', lookup_expr='gte')
    completed_at__lte = django_filters.DateTimeFilter(field_name='completed_at', lookup_expr='lte')
    completed_at__range = django_filters.DateTimeFromToRangeFilter(field_name='completed_at')

    # ===== FOREIGN KEY FILTERS =====
    customer = django_filters.UUIDFilter()
    user = django_filters.UUIDFilter()
    subscription = django_filters.UUIDFilter()
    product = django_filters.UUIDFilter()
    referred_by_agent = django_filters.UUIDFilter()
    school = django_filters.UUIDFilter()
    faculty = django_filters.UUIDFilter()
    country = django_filters.UUIDFilter()
    region_1 = django_filters.UUIDFilter()
    region_2 = django_filters.UUIDFilter()

    # ===== CHOICE FIELD FILTERS =====
    transaction_type = django_filters.ChoiceFilter(choices=Transaction.TRANSACTION_TYPE_CHOICES)
    status = django_filters.ChoiceFilter(choices=Transaction.STATUS_CHOICES)
    commission_config_source = django_filters.ChoiceFilter(choices=Transaction.COMMISSION_SOURCE_CHOICES)

    # ===== TEXT FIELD FILTERS =====
    transaction_number = django_filters.CharFilter(lookup_expr='iexact')
    transaction_number__contains = django_filters.CharFilter(field_name='transaction_number', lookup_expr='icontains')
    payment_method = django_filters.CharFilter(lookup_expr='icontains')
    payment_gateway = django_filters.CharFilter(lookup_expr='icontains')
    gateway_transaction_id = django_filters.CharFilter(lookup_expr='icontains')
    invoice_number = django_filters.CharFilter(lookup_expr='icontains')
    quickbooks_transaction_id = django_filters.CharFilter(lookup_expr='iexact')
    quickbooks_sync_status = django_filters.CharFilter(lookup_expr='iexact')

    # ===== NUMERIC FIELD FILTERS =====
    total_amount = django_filters.NumberFilter()
    total_amount__gte = django_filters.NumberFilter(field_name='total_amount', lookup_expr='gte')
    total_amount__lte = django_filters.NumberFilter(field_name='total_amount', lookup_expr='lte')
    total_amount__gt = django_filters.NumberFilter(field_name='total_amount', lookup_expr='gt')
    total_amount__lt = django_filters.NumberFilter(field_name='total_amount', lookup_expr='lt')
    total_amount__range = django_filters.RangeFilter(field_name='total_amount')

    net_amount = django_filters.NumberFilter()
    net_amount__gte = django_filters.NumberFilter(field_name='net_amount', lookup_expr='gte')
    net_amount__lte = django_filters.NumberFilter(field_name='net_amount', lookup_expr='lte')

    subtotal = django_filters.NumberFilter()
    subtotal__gte = django_filters.NumberFilter(field_name='subtotal', lookup_expr='gte')
    subtotal__lte = django_filters.NumberFilter(field_name='subtotal', lookup_expr='lte')

    # ===== OTHER FILTERS =====
    currency = django_filters.CharFilter(lookup_expr='iexact')

    # UTM tracking
    utm_source = django_filters.CharFilter(lookup_expr='icontains')
    utm_medium = django_filters.CharFilter(lookup_expr='icontains')
    utm_campaign = django_filters.CharFilter(lookup_expr='icontains')

    # Date collected
    date_collected = django_filters.DateTimeFilter()
    date_collected__gte = django_filters.DateTimeFilter(field_name='date_collected', lookup_expr='gte')
    date_collected__lte = django_filters.DateTimeFilter(field_name='date_collected', lookup_expr='lte')
    date_collected__range = django_filters.DateTimeFromToRangeFilter(field_name='date_collected')

    class Meta:
        model = Transaction
        fields = [
            'customer', 'user', 'subscription', 'product', 'referred_by_agent',
            'school', 'faculty', 'country', 'region_1', 'region_2',
            'transaction_type', 'status', 'currency', 'payment_method',
            'payment_gateway', 'commission_config_source'
        ]
