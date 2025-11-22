"""
Filters for Commission models
Provides comprehensive filtering including mandatory timestamp filtering
"""

import django_filters
from django.db.models import Q
from .models import Commission, CommissionPayment, CommissionConfigGlobal, CommissionConfigAgent


class CommissionFilter(django_filters.FilterSet):
    """
    Comprehensive filter for Commission model
    Supports financial filtering and incremental sync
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

    # Paid at filters
    paid_at = django_filters.DateTimeFilter()
    paid_at__gte = django_filters.DateTimeFilter(field_name='paid_at', lookup_expr='gte')
    paid_at__lte = django_filters.DateTimeFilter(field_name='paid_at', lookup_expr='lte')
    paid_at__isnull = django_filters.BooleanFilter(field_name='paid_at', lookup_expr='isnull')

    # Approved at filters
    approved_at = django_filters.DateTimeFilter()
    approved_at__gte = django_filters.DateTimeFilter(field_name='approved_at', lookup_expr='gte')
    approved_at__lte = django_filters.DateTimeFilter(field_name='approved_at', lookup_expr='lte')
    approved_at__isnull = django_filters.BooleanFilter(field_name='approved_at', lookup_expr='isnull')

    # ===== FOREIGN KEY FILTERS =====
    transaction = django_filters.UUIDFilter()
    agent = django_filters.UUIDFilter()
    payment = django_filters.UUIDFilter()
    payment__isnull = django_filters.BooleanFilter(field_name='payment', lookup_expr='isnull')
    approved_by = django_filters.UUIDFilter()
    approved_by__isnull = django_filters.BooleanFilter(field_name='approved_by', lookup_expr='isnull')

    # ===== CHOICE FIELD FILTERS =====
    status = django_filters.ChoiceFilter(
        choices=[
            ('pending', 'Pending'),
            ('approved', 'Approved'),
            ('paid', 'Paid'),
            ('cancelled', 'Cancelled'),
            ('on_hold', 'On Hold'),
        ]
    )

    # ===== NUMERIC FIELD FILTERS =====
    level = django_filters.NumberFilter()
    level__gte = django_filters.NumberFilter(field_name='level', lookup_expr='gte')
    level__lte = django_filters.NumberFilter(field_name='level', lookup_expr='lte')

    commission_amount = django_filters.NumberFilter()
    commission_amount__gte = django_filters.NumberFilter(field_name='commission_amount', lookup_expr='gte')
    commission_amount__lte = django_filters.NumberFilter(field_name='commission_amount', lookup_expr='lte')
    commission_amount__gt = django_filters.NumberFilter(field_name='commission_amount', lookup_expr='gt')
    commission_amount__lt = django_filters.NumberFilter(field_name='commission_amount', lookup_expr='lt')
    commission_amount__range = django_filters.RangeFilter(field_name='commission_amount')

    commission_rate = django_filters.NumberFilter()
    commission_rate__gte = django_filters.NumberFilter(field_name='commission_rate', lookup_expr='gte')
    commission_rate__lte = django_filters.NumberFilter(field_name='commission_rate', lookup_expr='lte')

    # ===== OTHER FILTERS =====
    currency = django_filters.CharFilter(lookup_expr='iexact')

    class Meta:
        model = Commission
        fields = [
            'transaction', 'agent', 'payment', 'status', 'level',
            'currency', 'approved_by'
        ]


class CommissionPaymentFilter(django_filters.FilterSet):
    """Filter for CommissionPayment model"""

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

    # Processed at filters
    processed_at = django_filters.DateTimeFilter()
    processed_at__gte = django_filters.DateTimeFilter(field_name='processed_at', lookup_expr='gte')
    processed_at__lte = django_filters.DateTimeFilter(field_name='processed_at', lookup_expr='lte')
    processed_at__isnull = django_filters.BooleanFilter(field_name='processed_at', lookup_expr='isnull')

    # Completed at filters
    completed_at = django_filters.DateTimeFilter()
    completed_at__gte = django_filters.DateTimeFilter(field_name='completed_at', lookup_expr='gte')
    completed_at__lte = django_filters.DateTimeFilter(field_name='completed_at', lookup_expr='lte')
    completed_at__isnull = django_filters.BooleanFilter(field_name='completed_at', lookup_expr='isnull')

    # ===== FOREIGN KEY FILTERS =====
    agent = django_filters.UUIDFilter()
    processed_by = django_filters.UUIDFilter()
    processed_by__isnull = django_filters.BooleanFilter(field_name='processed_by', lookup_expr='isnull')

    # ===== CHOICE FIELD FILTERS =====
    status = django_filters.ChoiceFilter(
        choices=[
            ('pending', 'Pending'),
            ('processing', 'Processing'),
            ('completed', 'Completed'),
            ('failed', 'Failed'),
            ('cancelled', 'Cancelled'),
        ]
    )
    payment_method = django_filters.ChoiceFilter(
        choices=[
            ('bank_transfer', 'Bank Transfer'),
            ('paypal', 'PayPal'),
            ('stripe', 'Stripe'),
            ('check', 'Check'),
            ('cash', 'Cash'),
            ('other', 'Other'),
        ]
    )

    # ===== TEXT FIELD FILTERS =====
    payment_number = django_filters.CharFilter(lookup_expr='iexact')
    payment_number__contains = django_filters.CharFilter(field_name='payment_number', lookup_expr='icontains')
    payment_gateway = django_filters.CharFilter(lookup_expr='icontains')
    gateway_transaction_id = django_filters.CharFilter(lookup_expr='icontains')
    bank_name = django_filters.CharFilter(lookup_expr='icontains')

    # ===== NUMERIC FIELD FILTERS =====
    total_amount = django_filters.NumberFilter()
    total_amount__gte = django_filters.NumberFilter(field_name='total_amount', lookup_expr='gte')
    total_amount__lte = django_filters.NumberFilter(field_name='total_amount', lookup_expr='lte')
    total_amount__gt = django_filters.NumberFilter(field_name='total_amount', lookup_expr='gt')
    total_amount__lt = django_filters.NumberFilter(field_name='total_amount', lookup_expr='lt')
    total_amount__range = django_filters.RangeFilter(field_name='total_amount')

    # ===== OTHER FILTERS =====
    currency = django_filters.CharFilter(lookup_expr='iexact')

    class Meta:
        model = CommissionPayment
        fields = [
            'agent', 'status', 'payment_method', 'currency', 'processed_by'
        ]


class CommissionConfigGlobalFilter(django_filters.FilterSet):
    """Filter for CommissionConfigGlobal model"""

    # ===== MANDATORY TIMESTAMP FILTERING =====
    created_at = django_filters.DateTimeFilter()
    created_at__gte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_at__lte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    created_at__range = django_filters.DateTimeFromToRangeFilter(field_name='created_at')

    updated_at = django_filters.DateTimeFilter()
    updated_at__gte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='gte')
    updated_at__lte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='lte')
    updated_at__range = django_filters.DateTimeFromToRangeFilter(field_name='updated_at')

    # Effective dates
    effective_from = django_filters.DateTimeFilter()
    effective_from__gte = django_filters.DateTimeFilter(field_name='effective_from', lookup_expr='gte')
    effective_from__lte = django_filters.DateTimeFilter(field_name='effective_from', lookup_expr='lte')

    effective_to = django_filters.DateTimeFilter()
    effective_to__gte = django_filters.DateTimeFilter(field_name='effective_to', lookup_expr='gte')
    effective_to__lte = django_filters.DateTimeFilter(field_name='effective_to', lookup_expr='lte')
    effective_to__isnull = django_filters.BooleanFilter(field_name='effective_to', lookup_expr='isnull')

    # ===== BOOLEAN FIELD FILTERS =====
    is_current = django_filters.BooleanFilter()

    # ===== CHOICE FIELD FILTERS =====
    commission_type = django_filters.ChoiceFilter(
        choices=[
            ('percentage', 'Percentage'),
            ('fixed', 'Fixed Amount')
        ]
    )

    # ===== NUMERIC FIELD FILTERS =====
    level = django_filters.NumberFilter()
    level__gte = django_filters.NumberFilter(field_name='level', lookup_expr='gte')
    level__lte = django_filters.NumberFilter(field_name='level', lookup_expr='lte')

    commission_value = django_filters.NumberFilter()
    commission_value__gte = django_filters.NumberFilter(field_name='commission_value', lookup_expr='gte')
    commission_value__lte = django_filters.NumberFilter(field_name='commission_value', lookup_expr='lte')

    # ===== FOREIGN KEY FILTERS =====
    created_by = django_filters.UUIDFilter()

    class Meta:
        model = CommissionConfigGlobal
        fields = ['level', 'commission_type', 'is_current', 'created_by']


class CommissionConfigAgentFilter(django_filters.FilterSet):
    """Filter for CommissionConfigAgent model"""

    # ===== MANDATORY TIMESTAMP FILTERING =====
    created_at = django_filters.DateTimeFilter()
    created_at__gte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_at__lte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    created_at__range = django_filters.DateTimeFromToRangeFilter(field_name='created_at')

    updated_at = django_filters.DateTimeFilter()
    updated_at__gte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='gte')
    updated_at__lte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='lte')
    updated_at__range = django_filters.DateTimeFromToRangeFilter(field_name='updated_at')

    # Effective dates
    effective_from = django_filters.DateTimeFilter()
    effective_from__gte = django_filters.DateTimeFilter(field_name='effective_from', lookup_expr='gte')
    effective_from__lte = django_filters.DateTimeFilter(field_name='effective_from', lookup_expr='lte')

    effective_to = django_filters.DateTimeFilter()
    effective_to__gte = django_filters.DateTimeFilter(field_name='effective_to', lookup_expr='gte')
    effective_to__lte = django_filters.DateTimeFilter(field_name='effective_to', lookup_expr='lte')
    effective_to__isnull = django_filters.BooleanFilter(field_name='effective_to', lookup_expr='isnull')

    # ===== FOREIGN KEY FILTERS =====
    agent = django_filters.UUIDFilter()
    created_by = django_filters.UUIDFilter()

    # ===== BOOLEAN FIELD FILTERS =====
    is_current = django_filters.BooleanFilter()

    # ===== CHOICE FIELD FILTERS =====
    commission_type = django_filters.ChoiceFilter(
        choices=[
            ('percentage', 'Percentage'),
            ('fixed', 'Fixed Amount')
        ]
    )

    # ===== NUMERIC FIELD FILTERS =====
    level = django_filters.NumberFilter()
    level__gte = django_filters.NumberFilter(field_name='level', lookup_expr='gte')
    level__lte = django_filters.NumberFilter(field_name='level', lookup_expr='lte')

    commission_value = django_filters.NumberFilter()
    commission_value__gte = django_filters.NumberFilter(field_name='commission_value', lookup_expr='gte')
    commission_value__lte = django_filters.NumberFilter(field_name='commission_value', lookup_expr='lte')

    class Meta:
        model = CommissionConfigAgent
        fields = ['agent', 'level', 'commission_type', 'is_current', 'created_by']
