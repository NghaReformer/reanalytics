# API Filtering Quick Reference
## ReAnalytics & Consulting Backend

## Quick Start

### Basic Filtering
```bash
# Filter by single field
GET /api/v1/customers/?is_active=true

# Filter by multiple fields (AND logic)
GET /api/v1/customers/?is_active=true&payment_status=active

# Filter with comparison operators
GET /api/v1/transactions/?total_amount__gte=100
```

### Timestamp Filtering (ALL ENDPOINTS)
```bash
# Get records created after a date
GET /api/v1/customers/?created_at__gte=2025-11-20T00:00:00Z

# Get records updated in last hour
GET /api/v1/transactions/?updated_at__gte=2025-11-21T13:00:00Z

# Get records in date range
GET /api/v1/agents/?created_at_after=2025-11-01&created_at_before=2025-11-30
```

### Search
```bash
# Search across multiple fields
GET /api/v1/customers/?search=john

# Search with filters
GET /api/v1/customers/?search=john&is_active=true
```

### Ordering
```bash
# Order ascending
GET /api/v1/customers/?ordering=created_at

# Order descending (use minus sign)
GET /api/v1/customers/?ordering=-created_at

# Multiple fields
GET /api/v1/customers/?ordering=-is_active,created_at
```

## Filter Operators

| Operator | Description | Example |
|----------|-------------|---------|
| (none) | Exact match | `status=active` |
| `__gte` | Greater than or equal | `total_amount__gte=100` |
| `__lte` | Less than or equal | `total_amount__lte=1000` |
| `__gt` | Greater than | `created_at__gt=2025-11-01` |
| `__lt` | Less than | `created_at__lt=2025-12-01` |
| `__icontains` | Case-insensitive contains | `email__icontains=gmail` |
| `__iexact` | Case-insensitive exact | `customer_number__iexact=cust123` |
| `__isnull` | Is null check | `user__isnull=true` |
| `__range` | Between two values | `created_at_after=X&created_at_before=Y` |

## Common Patterns

### Incremental Sync
```bash
# Store last sync time on frontend
# Then request only changed records:
GET /api/v1/customers/?updated_at__gte=2025-11-21T10:00:00Z
GET /api/v1/transactions/?updated_at__gte=2025-11-21T10:00:00Z
```

### Business Intelligence
```bash
# High-value customers
GET /api/v1/customers/?total_lifetime_value__gte=5000&ordering=-total_lifetime_value

# Recent transactions for an agent
GET /api/v1/transactions/?referred_by_agent=<uuid>&created_at__gte=2025-11-01&ordering=-created_at

# Pending commissions over $100
GET /api/v1/commissions/?status=pending&commission_amount__gte=100&ordering=-commission_amount
```

### Date Ranges
```bash
# Records in November 2025
GET /api/v1/transactions/?created_at__gte=2025-11-01&created_at__lte=2025-11-30

# Using range filter
GET /api/v1/transactions/?created_at_after=2025-11-01&created_at_before=2025-11-30

# Year/month filtering
GET /api/v1/customers/?date_of_birth__year=1990
```

## By Endpoint

### Customers
```bash
# Active customers
GET /api/v1/customers/?is_active=true

# Students at a school
GET /api/v1/customers/?customer_type=student&school=<id>

# Customers referred by agent
GET /api/v1/customers/?referred_by_agent=<uuid>

# High-value customers
GET /api/v1/customers/?total_lifetime_value__gte=5000

# Customers with pending agent applications
GET /api/v1/customers/?agent_application_status=pending
```

### Transactions
```bash
# Completed transactions
GET /api/v1/transactions/?status=completed

# High-value transactions
GET /api/v1/transactions/?total_amount__gte=500

# Transactions for a customer
GET /api/v1/transactions/?customer=<uuid>

# Stripe transactions
GET /api/v1/transactions/?payment_gateway__contains=stripe

# Transactions in date range
GET /api/v1/transactions/?created_at__gte=2025-11-01&created_at__lte=2025-11-30
```

### Agents
```bash
# Active agents
GET /api/v1/agents/?status=active

# Verified agents
GET /api/v1/agents/?verification_status=verified

# Agents in tier 1
GET /api/v1/agents/?tier_level=1

# Agents with upline
GET /api/v1/agents/?parent_agent=<uuid>

# Recently verified
GET /api/v1/agents/?verified_at__gte=2025-11-01
```

### Commissions
```bash
# Pending commissions
GET /api/v1/commissions/?status=pending

# Commissions for agent
GET /api/v1/commissions/?agent=<uuid>

# High-value commissions
GET /api/v1/commissions/?commission_amount__gte=100

# Level 1 commissions
GET /api/v1/commissions/?level=1

# Unpaid commissions
GET /api/v1/commissions/?paid_at__isnull=true&status=approved
```

### Subscriptions
```bash
# Active subscriptions
GET /api/v1/subscriptions/?status=active

# Expiring soon
GET /api/v1/subscriptions/?end_date__lte=2025-12-31&status=active

# High-value subscriptions
GET /api/v1/subscriptions/?price__gte=100

# Trial subscriptions
GET /api/v1/subscriptions/?is_trial=true

# Auto-renew enabled
GET /api/v1/subscriptions/?auto_renew=true
```

## Pagination

```bash
# Default (50 per page)
GET /api/v1/customers/

# Specific page
GET /api/v1/customers/?page=2

# Custom page size
GET /api/v1/customers/?page_size=100

# With filters
GET /api/v1/customers/?is_active=true&page=1&page_size=100
```

## Response Format

```json
{
  "count": 150,
  "next": "http://api.example.com/customers/?page=2",
  "previous": null,
  "results": [
    {
      "id": "uuid-here",
      "created_at": "2025-11-21T10:00:00Z",
      "updated_at": "2025-11-21T10:00:00Z",
      // ... other fields
    }
  ]
}
```

## Tips

### Performance
- Use timestamp filters for incremental sync
- Add `&page_size=` to control result size
- Use specific filters rather than broad searches
- Consider caching rarely-changing data

### Best Practices
- Always include `created_at` or `updated_at` ordering
- Use `__gte` for "since" queries (inclusive)
- URL encode special characters
- Store last sync timestamp on frontend

### Debugging
- Use Django Debug Toolbar in development
- Check Network tab in browser DevTools
- Test queries in Postman/Insomnia first
- Review API_FILTERING_DOCUMENTATION.md for details

## Error Handling

```bash
# Invalid filter field
GET /api/v1/customers/?invalid_field=value
# Returns 200 but ignores invalid filter

# Invalid UUID
GET /api/v1/customers/?referred_by_agent=invalid-uuid
# Returns 400 Bad Request

# Invalid date format
GET /api/v1/customers/?created_at__gte=invalid-date
# Returns 400 Bad Request
```

## Testing Examples

### cURL
```bash
# Basic filter
curl "http://localhost:8000/api/v1/customers/?is_active=true" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Multiple filters
curl "http://localhost:8000/api/v1/transactions/?status=completed&total_amount__gte=100" \
  -H "Authorization: Bearer YOUR_TOKEN"

# With search
curl "http://localhost:8000/api/v1/agents/?search=john&status=active" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### JavaScript/TypeScript
```typescript
// Fetch API
const response = await fetch('/api/v1/customers/?is_active=true&ordering=-created_at', {
  headers: {
    'Authorization': `Bearer ${token}`
  }
});

// Axios
const response = await axios.get('/api/v1/customers/', {
  params: {
    is_active: true,
    updated_at__gte: '2025-11-20T00:00:00Z',
    ordering: '-created_at'
  },
  headers: {
    'Authorization': `Bearer ${token}`
  }
});

// React Query
const { data } = useQuery({
  queryKey: ['customers', filters],
  queryFn: () => api.get('/customers/', { params: filters })
});
```

### Python Requests
```python
import requests

# Basic filter
response = requests.get(
    'http://localhost:8000/api/v1/customers/',
    params={'is_active': True},
    headers={'Authorization': f'Bearer {token}'}
)

# Multiple filters
response = requests.get(
    'http://localhost:8000/api/v1/transactions/',
    params={
        'status': 'completed',
        'total_amount__gte': 100,
        'ordering': '-created_at'
    },
    headers={'Authorization': f'Bearer {token}'}
)
```

## Need More Info?

- **Comprehensive Guide:** API_FILTERING_DOCUMENTATION.md
- **Implementation Details:** FILTERING_IMPLEMENTATION_SUMMARY.md
- **Model-specific filters:** Check `apps/{app_name}/filters.py`
