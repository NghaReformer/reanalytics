# API Filtering Documentation
## ReAnalytics & Consulting Backend

This document provides comprehensive information about the filtering capabilities implemented for all API endpoints in the ReAnalytics & Consulting backend.

## Overview

All GET endpoints now support:
1. **Mandatory Timestamp Filtering** - Enables incremental sync from frontend
2. **Comprehensive Field Filtering** - Filter by foreign keys, choices, booleans, text, numbers, and dates
3. **Search Capabilities** - Full-text search across relevant fields
4. **Ordering** - Sort results by any relevant field

## Configuration

### Django Settings
The following has been added to `config/settings.py`:

```python
INSTALLED_APPS = [
    # ...
    'django_filters',
    # ...
]

REST_FRAMEWORK = {
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    # ...
}
```

## Filter Files Created

The following filter files have been created with comprehensive filtering:

1. `/apps/transactions/filters.py` - TransactionFilter
2. `/apps/customers/filters.py` - CustomerFilter, CustomerLocationFilter, CustomerSatisfactionFilter
3. `/apps/agents/filters.py` - AgentFilter, AgentRelationshipFilter
4. `/apps/commissions/filters.py` - CommissionFilter, CommissionPaymentFilter, CommissionConfigGlobalFilter, CommissionConfigAgentFilter
5. `/apps/products/filters.py` - ProductFilter, ProductCategoryFilter
6. `/apps/subscriptions/filters.py` - SubscriptionFilter
7. `/apps/users/filters.py` - UserFilter, RoleFilter
8. `/apps/schools/filters.py` - SchoolFilter, SchoolFacultyFilter, SpecializationFilter
9. `/apps/geography/filters.py` - CountryFilter, RegionFilter
10. `/apps/testimonials/filters.py` - TestimonialFilter
11. `/apps/referrals/filters.py` - ReferralClickFilter, ReferralConversionFilter
12. `/apps/reports/filters.py` - FactAgentPerformanceDailyFilter

## Mandatory Timestamp Filtering

### Why It's Critical
Timestamp filtering enables efficient incremental synchronization. The frontend can request only records that have been created or updated since the last sync, dramatically reducing data transfer and improving performance.

### Available Filters (ALL Models)

#### Created At
- `created_at` - Exact match
- `created_at__gte` - Created on or after (inclusive)
- `created_at__lte` - Created on or before (inclusive)
- `created_at__gt` - Created after (exclusive)
- `created_at__lt` - Created before (exclusive)
- `created_at__range` - Between two timestamps (format: `created_at_after=X&created_at_before=Y`)

#### Updated At
- `updated_at` - Exact match
- `updated_at__gte` - Updated on or after
- `updated_at__lte` - Updated on or before
- `updated_at__gt` - Updated after
- `updated_at__lt` - Updated before
- `updated_at__range` - Between two timestamps

### Usage Examples

```bash
# Get all customers created after a specific date
GET /api/v1/customers/?created_at__gte=2025-11-20T00:00:00Z

# Get all transactions updated since last sync
GET /api/v1/transactions/?updated_at__gte=2025-11-21T10:30:00Z

# Get records created within a specific date range
GET /api/v1/agents/?created_at_after=2025-11-01&created_at_before=2025-11-30

# Combine with other filters
GET /api/v1/customers/?created_at__gte=2025-11-01&is_active=true&payment_status=active
```

## Model-Specific Filtering

### Transactions
**Endpoint:** `/api/v1/transactions/`

**Foreign Key Filters:**
- `customer`, `user`, `subscription`, `product`, `referred_by_agent`
- `school`, `faculty`, `country`, `region_1`, `region_2`

**Choice Field Filters:**
- `transaction_type` - subscription_charge, one_time_purchase, refund, chargeback
- `status` - pending, completed, failed, refunded, disputed
- `commission_config_source` - agent_config, global_config, manual_override, system_default

**Text Field Filters:**
- `transaction_number` (exact), `transaction_number__contains`
- `payment_method`, `payment_gateway`, `gateway_transaction_id`
- `invoice_number`, `quickbooks_transaction_id`, `quickbooks_sync_status`
- `utm_source`, `utm_medium`, `utm_campaign`

**Numeric Field Filters:**
- `total_amount`, `total_amount__gte`, `total_amount__lte`, `total_amount__range`
- `net_amount`, `subtotal`

**Date Field Filters:**
- `date_collected`, `date_collected__gte`, `date_collected__lte`

**Search Fields:**
- transaction_number, invoice_number, customer names/email, gateway_transaction_id, quickbooks_transaction_id

**Ordering Fields:**
- created_at, updated_at, completed_at, total_amount, net_amount, subtotal, transaction_number, date_collected

**Examples:**
```bash
# Get all completed transactions for a customer
GET /api/v1/transactions/?customer=<uuid>&status=completed

# Get high-value transactions in date range
GET /api/v1/transactions/?total_amount__gte=1000&created_at__gte=2025-11-01

# Get transactions by payment method
GET /api/v1/transactions/?payment_method__contains=stripe&status=completed

# Search and order
GET /api/v1/transactions/?search=INV-2025&ordering=-total_amount
```

### Customers
**Endpoint:** `/api/v1/customers/`

**Foreign Key Filters:**
- `user`, `country`, `region_1`, `region_2`
- `school`, `faculty`, `specialization`
- `referred_by_agent`, `parent_agent`, `converted_to_agent`
- Support for `__isnull` checks (e.g., `user__isnull=true`)

**Choice Field Filters:**
- `customer_type` - individual, student, corporate, government
- `payment_status` - active, inactive, suspended, defaulted
- `agent_application_status` - not_applied, pending, under_review, approved, rejected, converted

**Boolean Field Filters:**
- `is_active`, `wants_to_become_agent`

**Text Field Filters:**
- `customer_number` (exact/contains), `email`, `first_name`, `last_name`
- `phone`, `city`, `customer_segment`, `registration_source`
- `student_id`, `imel_code`

**Numeric Field Filters:**
- `total_lifetime_value` (with gte, lte, gt, lt)
- `outstanding_balance`, `credit_limit`, `referral_level`
- `enrollment_year`, `graduation_year`

**Date Field Filters:**
- `date_of_birth`, `last_purchase_at`, `agent_application_date`

**Search Fields:**
- customer_number, first_name, last_name, email, phone, student_id, imel_code

**Ordering Fields:**
- created_at, updated_at, last_purchase_at, total_lifetime_value, outstanding_balance, customer_number, first_name, last_name, enrollment_year, graduation_year

**Examples:**
```bash
# Get active customers who want to become agents
GET /api/v1/customers/?is_active=true&wants_to_become_agent=true

# Get students at a specific school
GET /api/v1/customers/?customer_type=student&school=<id>

# Get high-value customers
GET /api/v1/customers/?total_lifetime_value__gte=5000&ordering=-total_lifetime_value

# Get customers with pending agent applications
GET /api/v1/customers/?agent_application_status=pending&ordering=agent_application_date
```

### Agents
**Endpoint:** `/api/v1/agents/`

**Foreign Key Filters:**
- `user`, `parent_agent`, `country`, `region`
- `verified_by`, `approved_by`
- Support for `__isnull` checks

**Choice Field Filters:**
- `status` - pending, active, suspended, terminated
- `verification_status` - unverified, pending, verified, rejected

**Text Field Filters:**
- `agent_code` (exact/contains), `email`, `first_name`, `last_name`
- `phone`, `city`, `referral_link_slug`, `payment_method`, `tax_country`

**Numeric Field Filters:**
- `tier_level`, `tier_level__gte`, `tier_level__lte`

**Date Field Filters:**
- `verified_at`, `approved_at` (with gte, lte, isnull)

**Search Fields:**
- agent_code, email, first_name, last_name, phone, referral_link_slug

**Ordering Fields:**
- created_at, updated_at, agent_code, tier_level, verified_at, approved_at

**Examples:**
```bash
# Get all active agents
GET /api/v1/agents/?status=active&verification_status=verified

# Get agents in a specific tier
GET /api/v1/agents/?tier_level=1&status=active

# Get recently verified agents
GET /api/v1/agents/?verified_at__gte=2025-11-01&ordering=-verified_at

# Get agents by upline
GET /api/v1/agents/?parent_agent=<uuid>&status=active
```

### Commissions
**Endpoint:** `/api/v1/commissions/`

**Foreign Key Filters:**
- `transaction`, `agent`, `payment`, `approved_by`
- Support for `__isnull` checks

**Choice Field Filters:**
- `status` - pending, approved, paid, cancelled, on_hold

**Text Field Filters:**
- `currency`

**Numeric Field Filters:**
- `level`, `commission_amount` (with gte, lte, gt, lt, range)
- `commission_rate`

**Date Field Filters:**
- `paid_at`, `approved_at` (with gte, lte, isnull)

**Search Fields:**
- transaction__transaction_number, agent__agent_code, agent__user__email

**Ordering Fields:**
- created_at, updated_at, commission_amount, level, paid_at, approved_at

**Examples:**
```bash
# Get pending commissions for an agent
GET /api/v1/commissions/?agent=<uuid>&status=pending

# Get high-value commissions
GET /api/v1/commissions/?commission_amount__gte=100&ordering=-commission_amount

# Get unpaid commissions
GET /api/v1/commissions/?paid_at__isnull=true&status=approved

# Get commissions by level
GET /api/v1/commissions/?level=1&agent=<uuid>&ordering=-created_at
```

### Subscriptions
**Endpoint:** `/api/v1/subscriptions/`

**Foreign Key Filters:**
- `customer`, `user`, `product`, `product_price`, `cancelled_by`
- Support for `__isnull` checks

**Choice Field Filters:**
- `status` - active, cancelled, expired, suspended, past_due, trial, pending
- `billing_period` - monthly, quarterly, annual, custom
- `cancellation_reason`

**Boolean Field Filters:**
- `is_trial`, `auto_renew`

**Text Field Filters:**
- `subscription_number` (exact/contains), `stripe_subscription_id`, `paypal_subscription_id`, `currency`

**Numeric Field Filters:**
- `price` (with gte, lte, gt, lt, range)
- `quantity`, `trial_days`, `billing_cycle_days`

**Date Field Filters:**
- `start_date`, `end_date`, `next_billing_date`, `last_billing_date`, `trial_end_date`, `cancelled_at`
- All support gte, lte, isnull, range

**Search Fields:**
- subscription_number, customer names/email

**Ordering Fields:**
- created_at, updated_at, start_date, end_date, next_billing_date, price

**Examples:**
```bash
# Get active subscriptions
GET /api/v1/subscriptions/?status=active&auto_renew=true

# Get expiring subscriptions
GET /api/v1/subscriptions/?end_date__lte=2025-12-31&status=active

# Get high-value subscriptions
GET /api/v1/subscriptions/?price__gte=100&ordering=-price

# Get subscriptions due for billing
GET /api/v1/subscriptions/?next_billing_date__lte=2025-11-30&status=active
```

### Users
**Endpoint:** `/api/v1/users/`

**Boolean Field Filters:**
- `is_active`, `is_staff`, `is_verified`, `is_superuser`

**Text Field Filters:**
- `email`, `first_name`, `last_name`, `phone`, `timezone`, `language`

**Numeric Field Filters:**
- `failed_login_attempts` (with gte, lte, gt)

**Date Field Filters:**
- `last_login`, `email_verified_at`, `email_verification_sent_at`
- `last_password_change`, `account_locked_until`
- All support gte, lte, isnull

**Search Fields:**
- email, first_name, last_name, phone

**Ordering Fields:**
- created_at, updated_at, email, last_login, email_verified_at

**Examples:**
```bash
# Get active verified users
GET /api/v1/users/?is_active=true&is_verified=true

# Get recently logged in users
GET /api/v1/users/?last_login__gte=2025-11-01&ordering=-last_login

# Get unverified users
GET /api/v1/users/?email_verified_at__isnull=true&is_active=true

# Get locked accounts
GET /api/v1/users/?account_locked_until__isnull=false
```

## Search Functionality

All endpoints support full-text search using the `search` parameter:

```bash
# Search customers by name or email
GET /api/v1/customers/?search=john@example.com

# Search transactions by transaction number
GET /api/v1/transactions/?search=TXN-2025

# Search agents by code
GET /api/v1/agents/?search=AGT-12345
```

## Ordering/Sorting

Use the `ordering` parameter to sort results:

```bash
# Order by created date (newest first)
GET /api/v1/customers/?ordering=-created_at

# Order by name (ascending)
GET /api/v1/customers/?ordering=first_name

# Multiple sort fields
GET /api/v1/transactions/?ordering=-created_at,status
```

## Pagination

All list endpoints are paginated (default: 50 items per page):

```bash
# Get page 2
GET /api/v1/customers/?page=2

# Change page size
GET /api/v1/customers/?page=1&page_size=100
```

## Combined Query Examples

### Incremental Sync Pattern
```bash
# Frontend stores last sync time: 2025-11-21T10:00:00Z
# On next sync, request only changed records:

GET /api/v1/customers/?updated_at__gte=2025-11-21T10:00:00Z
GET /api/v1/transactions/?updated_at__gte=2025-11-21T10:00:00Z
GET /api/v1/agents/?updated_at__gte=2025-11-21T10:00:00Z
GET /api/v1/commissions/?updated_at__gte=2025-11-21T10:00:00Z
```

### Complex Business Queries
```bash
# Get active customers referred by a specific agent in Q4 2025
GET /api/v1/customers/?referred_by_agent=<uuid>&is_active=true&created_at__gte=2025-10-01&created_at__lte=2025-12-31

# Get high-value completed transactions for active subscriptions
GET /api/v1/transactions/?status=completed&total_amount__gte=500&subscription__status=active

# Get pending commissions for level 1 agents in a specific region
GET /api/v1/commissions/?status=pending&level=1&agent__country=<id>&ordering=-commission_amount
```

## Performance Considerations

1. **Use timestamp filters for incremental sync** - Reduces data transfer dramatically
2. **Index-backed filters** - All foreign keys, choice fields, and timestamps are indexed
3. **Combine filters** - Multiple filters use AND logic for precise results
4. **Pagination** - Always use pagination for large result sets
5. **Select specific fields** - Consider using field selection in serializers

## Testing Filters

You can test all filters using:
- **Django Admin** - Built-in filter UI
- **Postman/Insomnia** - API testing tools
- **curl** - Command line
- **Django Debug Toolbar** - Check query performance

Example test queries:
```bash
# Test timestamp filtering
curl "http://localhost:8000/api/v1/customers/?created_at__gte=2025-11-01" -H "Authorization: Bearer <token>"

# Test combined filters
curl "http://localhost:8000/api/v1/transactions/?status=completed&total_amount__gte=100&ordering=-created_at" -H "Authorization: Bearer <token>"

# Test search
curl "http://localhost:8000/api/v1/agents/?search=john" -H "Authorization: Bearer <token>"
```

## Migration Notes

### Before (Old Style)
```python
# Old filterset_fields approach
filterset_fields = ['status', 'is_active']
```

### After (New Style)
```python
# New filterset_class approach with comprehensive filtering
from .filters import CustomerFilter

class CustomerViewSet(viewsets.ModelViewSet):
    filterset_class = CustomerFilter  # Provides 50+ filter options
    search_fields = ['email', 'first_name', 'last_name']
    ordering_fields = ['created_at', 'updated_at', 'total_lifetime_value']
    ordering = ['-created_at']
```

## Support for Frontend Development

The filtering system is designed to support modern frontend architectures:

### React Query / TanStack Query
```javascript
const { data } = useQuery({
  queryKey: ['customers', filters],
  queryFn: () => fetchCustomers({
    updated_at__gte: lastSyncTime,
    is_active: true,
    ordering: '-created_at'
  })
});
```

### Redux Toolkit Query
```javascript
const { data } = useGetCustomersQuery({
  updated_at__gte: lastSyncTime,
  payment_status: 'active',
  page: 1
});
```

### Apollo Client (if using GraphQL)
```javascript
const { data } = useQuery(GET_CUSTOMERS, {
  variables: {
    filters: {
      updatedAtGte: lastSyncTime,
      isActive: true
    }
  }
});
```

## Future Enhancements

Potential future improvements:
1. GraphQL support with same filter capabilities
2. Elasticsearch integration for advanced search
3. Real-time subscriptions via WebSockets
4. Filter presets and saved searches
5. Bulk export with filters

## Troubleshooting

### Filter not working
- Check if filter exists in FilterSet class
- Verify field name matches model field
- Ensure proper data type (UUID for foreign keys, ISO datetime for dates)

### Performance issues
- Add database indexes for frequently filtered fields
- Use select_related/prefetch_related in ViewSet queryset
- Consider caching for rarely-changing data

### Unexpected results
- Check for typos in parameter names
- Verify filter logic (gte vs gt, etc.)
- Use Django Debug Toolbar to inspect actual SQL queries

## Contact

For questions or issues related to API filtering:
- Backend team: Review this documentation
- Frontend team: Use provided examples
- DevOps: Monitor query performance via logs
