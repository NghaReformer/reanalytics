# API Filtering, Searching & Ordering Implementation Guide

## Overview

This guide provides specifications for implementing comprehensive filtering, searching, and ordering across all ReAnalytics API endpoints.

## Current Configuration

The REST_FRAMEWORK settings in `config/settings.py` already include:

```python
'DEFAULT_FILTER_BACKENDS': [
    'django_filters.rest_framework.DjangoFilterBackend',
    'rest_framework.filters.SearchFilter',
    'rest_framework.filters.OrderingFilter',
],
```

## Implementation Required

### 1. Agent Filters (`apps/agents/filters.py`)

```python
import django_filters
from .models import Agent

class AgentFilter(django_filters.FilterSet):
    # Exact matches
    status = django_filters.ChoiceFilter(choices=Agent.STATUS_CHOICES)
    tier_level = django_filters.ChoiceFilter(choices=Agent.TIER_LEVEL_CHOICES)
    verification_status = django_filters.ChoiceFilter(choices=Agent.VERIFICATION_STATUS_CHOICES)

    # Related filters
    parent_agent = django_filters.UUIDFilter(field_name='parent_relationships__parent_agent')
    country = django_filters.UUIDFilter()
    region = django_filters.UUIDFilter()

    # Date range filters
    created_after = django_filters.DateFilter(field_name='created_at', lookup_expr='gte')
    created_before = django_filters.DateFilter(field_name='created_at', lookup_expr='lte')
    approved_after = django_filters.DateFilter(field_name='approved_at', lookup_expr='gte')
    approved_before = django_filters.DateFilter(field_name='approved_at', lookup_expr='lte')

    # Boolean filters
    is_verified = django_filters.BooleanFilter(field_name='verification_status', method='filter_is_verified')

    class Meta:
        model = Agent
        fields = {
            'agent_code': ['exact', 'icontains'],
            'email': ['exact', 'icontains'],
            'phone': ['exact', 'icontains'],
            'status': ['exact'],
            'tier_level': ['exact'],
        }

    def filter_is_verified(self, queryset, name, value):
        if value:
            return queryset.filter(verification_status='verified')
        return queryset.exclude(verification_status='verified')

# Add to ViewSet:
class AgentViewSet(viewsets.ModelViewSet):
    filterset_class = AgentFilter
    search_fields = ['agent_code', 'first_name', 'last_name', 'email', 'phone']
    ordering_fields = ['created_at', 'agent_code', 'first_name', 'last_name', 'tier_level', 'status']
    ordering = ['-created_at']
```

### 2. Transaction Filters (`apps/transactions/filters.py`)

```python
import django_filters
from .models import Transaction

class TransactionFilter(django_filters.FilterSet):
    # Status and method
    status = django_filters.ChoiceFilter(choices=Transaction.STATUS_CHOICES)
    payment_method = django_filters.ChoiceFilter(choices=Transaction.PAYMENT_METHOD_CHOICES)
    payment_status = django_filters.ChoiceFilter(choices=Transaction.PAYMENT_STATUS_CHOICES)

    # Related filters
    customer = django_filters.UUIDFilter()
    product = django_filters.UUIDFilter()
    agent = django_filters.UUIDFilter(field_name='referred_by_agent')
    subscription = django_filters.UUIDFilter()

    # Amount range
    total_amount_min = django_filters.NumberFilter(field_name='total_amount', lookup_expr='gte')
    total_amount_max = django_filters.NumberFilter(field_name='total_amount', lookup_expr='lte')

    # Date range
    created_after = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_before = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    completed_after = django_filters.DateTimeFilter(field_name='completed_at', lookup_expr='gte')
    completed_before = django_filters.DateTimeFilter(field_name='completed_at', lookup_expr='lte')

    # Date shortcuts
    date = django_filters.DateFilter(field_name='created_at__date')
    month = django_filters.NumberFilter(field_name='created_at__month')
    year = django_filters.NumberFilter(field_name='created_at__year')

    class Meta:
        model = Transaction
        fields = {
            'transaction_number': ['exact', 'icontains'],
            'status': ['exact'],
            'payment_method': ['exact'],
            'payment_status': ['exact'],
        }

# Add to ViewSet:
class TransactionViewSet(viewsets.ModelViewSet):
    filterset_class = TransactionFilter
    search_fields = ['transaction_number', 'customer__email', 'customer__first_name', 'customer__last_name']
    ordering_fields = ['created_at', 'total_amount', 'status', 'transaction_number']
    ordering = ['-created_at']
```

### 3. Commission Filters (`apps/commissions/filters.py`)

```python
import django_filters
from .models import Commission

class CommissionFilter(django_filters.FilterSet):
    # Status
    status = django_filters.ChoiceFilter(choices=Commission.STATUS_CHOICES)
    level = django_filters.NumberFilter()

    # Related filters
    agent = django_filters.UUIDFilter()
    transaction = django_filters.UUIDFilter()
    payment = django_filters.UUIDFilter(field_name='commission_payment')

    # Amount range
    commission_amount_min = django_filters.NumberFilter(field_name='commission_amount', lookup_expr='gte')
    commission_amount_max = django_filters.NumberFilter(field_name='commission_amount', lookup_expr='lte')

    # Date range
    created_after = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_before = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    approved_after = django_filters.DateTimeFilter(field_name='approved_at', lookup_expr='gte')
    approved_before = django_filters.DateTimeFilter(field_name='approved_at', lookup_expr='lte')

    # Boolean filters
    is_paid = django_filters.BooleanFilter(method='filter_is_paid')
    is_approved = django_filters.BooleanFilter(method='filter_is_approved')

    class Meta:
        model = Commission
        fields = ['status', 'level', 'agent', 'transaction']

    def filter_is_paid(self, queryset, name, value):
        if value:
            return queryset.filter(status='paid')
        return queryset.exclude(status='paid')

    def filter_is_approved(self, queryset, name, value):
        if value:
            return queryset.filter(status__in=['approved', 'paid'])
        return queryset.filter(status='pending')

# Add to ViewSet:
class CommissionViewSet(viewsets.ModelViewSet):
    filterset_class = CommissionFilter
    search_fields = ['agent__agent_code', 'agent__email', 'transaction__transaction_number']
    ordering_fields = ['created_at', 'commission_amount', 'status', 'level']
    ordering = ['-created_at']
```

### 4. Customer Filters (`apps/customers/filters.py`)

```python
import django_filters
from .models import Customer

class CustomerFilter(django_filters.FilterSet):
    # Status
    is_active = django_filters.BooleanFilter()

    # Related filters
    agent = django_filters.UUIDFilter(field_name='referred_by_agent')
    school = django_filters.UUIDFilter()
    country = django_filters.UUIDFilter()

    # Date range
    created_after = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_before = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')

    # Special filters
    wants_agent_upgrade = django_filters.BooleanFilter(field_name='wants_to_become_agent')

    class Meta:
        model = Customer
        fields = {
            'customer_number': ['exact', 'icontains'],
            'email': ['exact', 'icontains'],
            'phone': ['exact', 'icontains'],
            'is_active': ['exact'],
        }

# Add to ViewSet:
class CustomerViewSet(viewsets.ModelViewSet):
    filterset_class = CustomerFilter
    search_fields = ['customer_number', 'first_name', 'last_name', 'email', 'phone']
    ordering_fields = ['created_at', 'first_name', 'last_name', 'customer_number']
    ordering = ['-created_at']
```

### 5. Subscription Filters (`apps/subscriptions/filters.py`)

```python
import django_filters
from .models import Subscription

class SubscriptionFilter(django_filters.FilterSet):
    # Status
    status = django_filters.ChoiceFilter(choices=Subscription.STATUS_CHOICES)
    billing_cycle = django_filters.ChoiceFilter(choices=Subscription.BILLING_CYCLE_CHOICES)

    # Related filters
    customer = django_filters.UUIDFilter()
    product = django_filters.UUIDFilter()
    agent = django_filters.UUIDFilter(field_name='referred_by_agent')

    # Date range
    created_after = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_before = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    renewal_after = django_filters.DateFilter(field_name='next_billing_date', lookup_expr='gte')
    renewal_before = django_filters.DateFilter(field_name='next_billing_date', lookup_expr='lte')

    # Boolean filters
    is_active = django_filters.BooleanFilter(method='filter_is_active')
    has_failed_payments = django_filters.BooleanFilter(method='filter_has_failed_payments')

    class Meta:
        model = Subscription
        fields = ['status', 'billing_cycle', 'customer', 'product']

    def filter_is_active(self, queryset, name, value):
        if value:
            return queryset.filter(status='active')
        return queryset.exclude(status='active')

    def filter_has_failed_payments(self, queryset, name, value):
        if value:
            return queryset.filter(failed_payment_count__gt=0)
        return queryset.filter(failed_payment_count=0)

# Add to ViewSet:
class SubscriptionViewSet(viewsets.ModelViewSet):
    filterset_class = SubscriptionFilter
    search_fields = ['customer__email', 'customer__first_name', 'product__name']
    ordering_fields = ['created_at', 'next_billing_date', 'status']
    ordering = ['-created_at']
```

### 6. Audit Log Filters (`apps/audit/filters.py`)

```python
import django_filters
from .models import AuditLog

class AuditLogFilter(django_filters.FilterSet):
    # Action and resource
    action = django_filters.ChoiceFilter(choices=AuditLog.ACTION_CHOICES)
    resource_type = django_filters.CharFilter()
    resource_id = django_filters.CharFilter()
    severity = django_filters.ChoiceFilter(choices=AuditLog.SEVERITY_CHOICES)

    # User filters
    user = django_filters.UUIDFilter()
    user_email = django_filters.CharFilter(lookup_expr='icontains')
    ip_address = django_filters.CharFilter()

    # Date range
    timestamp_after = django_filters.DateTimeFilter(field_name='timestamp', lookup_expr='gte')
    timestamp_before = django_filters.DateTimeFilter(field_name='timestamp', lookup_expr='lte')

    # Boolean filters
    success = django_filters.BooleanFilter()

    class Meta:
        model = AuditLog
        fields = ['action', 'resource_type', 'severity', 'success', 'user']

# Add to ViewSet:
class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    filterset_class = AuditLogFilter
    search_fields = ['action', 'resource_type', 'resource_repr', 'user_email']
    ordering_fields = ['timestamp', 'action', 'severity']
    ordering = ['-timestamp']
```

## Implementation Steps

1. **Create filter files** in each app:
   - `apps/agents/filters.py`
   - `apps/customers/filters.py`
   - `apps/transactions/filters.py`
   - `apps/commissions/filters.py`
   - `apps/subscriptions/filters.py`
   - `apps/audit/filters.py`
   - `apps/products/filters.py`
   - `apps/payments/filters.py`

2. **Update ViewSets** to use filters:
```python
from .filters import AgentFilter

class AgentViewSet(viewsets.ModelViewSet):
    queryset = Agent.objects.all()
    serializer_class = AgentSerializer
    filterset_class = AgentFilter
    search_fields = ['agent_code', 'first_name', 'last_name', 'email']
    ordering_fields = ['created_at', 'agent_code', 'status']
    ordering = ['-created_at']
```

3. **Test filters** with example queries:
```bash
# Filter by status
GET /api/v1/agents/?status=active

# Search
GET /api/v1/agents/?search=john

# Order
GET /api/v1/agents/?ordering=-created_at

# Combine
GET /api/v1/agents/?status=active&tier_level=gold&ordering=-created_at&search=smith

# Date range
GET /api/v1/transactions/?created_after=2024-01-01&created_before=2024-12-31

# Amount range
GET /api/v1/transactions/?total_amount_min=100&total_amount_max=1000

# Related object
GET /api/v1/commissions/?agent=550e8400-e29b-41d4-a716-446655440000
```

## Common Filter Patterns

### Date Range Filters
```python
created_after = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
created_before = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
```

### Amount Range Filters
```python
amount_min = django_filters.NumberFilter(field_name='amount', lookup_expr='gte')
amount_max = django_filters.NumberFilter(field_name='amount', lookup_expr='lte')
```

### Boolean Filters with Custom Logic
```python
is_active = django_filters.BooleanFilter(method='filter_is_active')

def filter_is_active(self, queryset, name, value):
    if value:
        return queryset.filter(status='active')
    return queryset.exclude(status='active')
```

### Related Object Filters
```python
agent = django_filters.UUIDFilter(field_name='referred_by_agent')
parent = django_filters.UUIDFilter(field_name='parent_relationships__parent_agent')
```

## Search Fields Best Practices

```python
# Agent search
search_fields = ['agent_code', 'first_name', 'last_name', 'email', 'phone']

# Transaction search
search_fields = ['transaction_number', 'customer__email', 'customer__first_name']

# Commission search
search_fields = ['agent__agent_code', 'transaction__transaction_number']
```

## Ordering Fields Best Practices

```python
# Common ordering fields
ordering_fields = [
    'created_at',  # Default timestamp
    'updated_at',  # Update timestamp
    'amount',      # Monetary values
    'status',      # Status fields
    'name',        # Name fields
]

# Default ordering (newest first)
ordering = ['-created_at']
```

## Performance Optimization

### Add Database Indexes

Update models to include indexes for frequently filtered fields:

```python
class Meta:
    indexes = [
        models.Index(fields=['status', 'created_at']),
        models.Index(fields=['agent', 'status']),
        models.Index(fields=['-created_at']),
    ]
```

### Use select_related and prefetch_related

In ViewSets:

```python
def get_queryset(self):
    return Transaction.objects.select_related(
        'customer',
        'product',
        'referred_by_agent'
    ).prefetch_related(
        'commissions'
    )
```

## Testing Filters

```python
# apps/agents/tests/test_filters.py
from django.test import TestCase
from .factories import AgentFactory
from .filters import AgentFilter

class AgentFilterTest(TestCase):
    def test_status_filter(self):
        active = AgentFactory(status='active')
        inactive = AgentFactory(status='inactive')

        f = AgentFilter({'status': 'active'}, queryset=Agent.objects.all())

        self.assertEqual(f.qs.count(), 1)
        self.assertEqual(f.qs.first(), active)

    def test_date_range_filter(self):
        old = AgentFactory(created_at='2023-01-01')
        new = AgentFactory(created_at='2024-01-01')

        f = AgentFilter({
            'created_after': '2023-12-01'
        }, queryset=Agent.objects.all())

        self.assertEqual(f.qs.count(), 1)
        self.assertEqual(f.qs.first(), new)
```

## Documentation

Add filter documentation to API docs:

```python
from apps.core.api_docs import *

@extend_schema(
    parameters=[
        OpenApiParameter('status', type=str, description='Filter by status'),
        OpenApiParameter('created_after', type=OpenApiTypes.DATE, description='Created after date'),
        ...
    ]
)
class AgentViewSet(viewsets.ModelViewSet):
    ...
```

## Summary

Once implemented, users can:
- **Filter** by any field with exact, range, or boolean logic
- **Search** across multiple text fields
- **Order** results by any specified field
- **Combine** filters, search, and ordering in a single query
- **Paginate** through filtered/ordered results

This provides a powerful, flexible API that meets modern SaaS standards.
