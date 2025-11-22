# Quick Fixes for ReAnalytics API Issues

## Critical Issue #1: Subscription AttributeError

### Problem
```
'User' object has no attribute 'user_type'
```

### How to Find the Bug

```bash
# Search for user_type references in subscriptions app
cd /mnt/d/scripts_path/reanalytics/backend
grep -r "user_type" apps/subscriptions/
```

### Likely Locations
1. `apps/subscriptions/views.py` - ViewSet or queryset filtering
2. `apps/subscriptions/serializers.py` - Serializer field access
3. `apps/subscriptions/models.py` - Model property/method

### Fix Options

**Option A: Remove user_type reference**
If user_type isn't needed, just remove the reference.

**Option B: Use proper relationships**
```python
# Instead of:
user.user_type

# Use:
hasattr(user, 'agent')  # Check if user is an agent
hasattr(user, 'customer')  # Check if user is a customer

# Or:
user_type = 'agent' if hasattr(user, 'agent') else 'customer'
```

**Option C: Add user_type to User model**
```python
# In apps/users/models.py
class User(AbstractUser):
    # ... existing fields ...

    @property
    def user_type(self):
        """Determine user type based on related models"""
        if hasattr(self, 'agent'):
            return 'agent'
        elif hasattr(self, 'customer'):
            return 'customer'
        else:
            return 'user'
```

### Test the Fix
```bash
# After fixing, test:
curl http://localhost:7000/api/v1/subscriptions/ \
  -H "Authorization: Bearer YOUR_TOKEN"

# Should return 200, not 500
```

---

## Critical Issue #2: Audit Tables Missing

### Problem
```
relation "audit_logs" does not exist
relation "data_access_logs" does not exist
```

### The Fix

```bash
# Navigate to backend directory
cd /mnt/d/scripts_path/reanalytics/backend

# Check current migrations
python manage.py showmigrations audit

# Create new migrations for audit app
python manage.py makemigrations audit

# Apply migrations
python manage.py migrate audit

# Verify tables were created
python manage.py dbshell
# In PostgreSQL:
\dt audit*
\dt data_access*
\q
```

### If No Migrations Created

Check `apps/audit/models.py` - the models should have:

```python
class AuditLog(models.Model):
    class Meta:
        db_table = 'audit_logs'
        # ... other meta options

class DataAccessLog(models.Model):
    class Meta:
        db_table = 'data_access_logs'
        # ... other meta options
```

### Test the Fix
```bash
# After creating tables:
curl http://localhost:7000/api/v1/audit/logs/ \
  -H "Authorization: Bearer YOUR_TOKEN"

# Should return 200 with empty list, not 500
```

---

## Critical Issue #3: Product Creation Validation

### Problem
```json
{
  "product_type": ["This field is required."]
}
```

### Find the Field Definition

```bash
# Check the Product model
grep -A 5 "product_type" apps/products/models.py
```

### Fix Option A: Document the Field

Update the serializer or OpenAPI schema to show:
```python
# In apps/products/serializers.py
class ProductSerializer(serializers.ModelSerializer):
    product_type = serializers.ChoiceField(
        choices=['physical', 'digital', 'service', 'subscription'],
        required=True,
        help_text="Type of product"
    )
```

### Fix Option B: Make it Optional

```python
# In apps/products/models.py
class Product(models.Model):
    product_type = models.CharField(
        max_length=50,
        default='digital',  # Add default
        blank=True,  # Make optional
    )
```

### Test the Fix

```bash
# Try creating a product with product_type:
curl -X POST http://localhost:7000/api/v1/products/products/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Product",
    "slug": "test-product-123",
    "description": "Test",
    "category": 1,
    "product_type": "digital",
    "is_active": true,
    "is_subscription": true,
    "base_price": "99.99"
  }'
```

---

## Medium Issue: Slow Customer Endpoints

### Problem
- `GET /api/v1/customers/customers/stats/` → 782ms
- `GET /api/v1/customers/customer-locations/` → 884ms

### Investigation

```bash
# Enable Django SQL logging
# In settings.py, add:
LOGGING = {
    'version': 1,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'loggers': {
        'django.db.backends': {
            'handlers': ['console'],
            'level': 'DEBUG',
        },
    },
}

# Then check the query count
```

### Common Fixes

**Add select_related / prefetch_related:**
```python
# In apps/customers/views.py
class CustomerViewSet(viewsets.ModelViewSet):
    def get_queryset(self):
        return Customer.objects.select_related(
            'user', 'country', 'region_1'
        ).prefetch_related(
            'subscriptions', 'transactions'
        )
```

**Add database indexes:**
```python
# In apps/customers/models.py
class Customer(models.Model):
    class Meta:
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['created_at']),
            models.Index(fields=['status']),
        ]
```

**Use aggregation instead of Python loops:**
```python
# Instead of:
total = sum(customer.total_spent for customer in customers)

# Use:
from django.db.models import Sum
total = Customer.objects.aggregate(Sum('total_spent'))['total_spent__sum']
```

---

## Testing Multi-Level Commission Workflow

### The Challenge
Cannot easily create multiple agents because each agent needs a unique user.

### Solution: Create Users First

```python
# Create a management command or script:
# apps/agents/management/commands/create_test_agents.py

from django.core.management.base import BaseCommand
from apps.users.models import User
from apps.agents.models import Agent

class Command(BaseCommand):
    def handle(self, *args, **options):
        # Create level 1 agent
        user1 = User.objects.create_user(
            email='agent1@test.com',
            password='test123',
            first_name='Agent',
            last_name='Level1'
        )
        agent1 = Agent.objects.create(
            user=user1,
            tier_level=0,  # Bronze
            status='active'
        )

        # Create level 2 agent
        user2 = User.objects.create_user(
            email='agent2@test.com',
            password='test123',
            first_name='Agent',
            last_name='Level2'
        )
        agent2 = Agent.objects.create(
            user=user2,
            parent_agent=agent1,
            tier_level=0,
            status='active'
        )

        # Create level 3 agent
        user3 = User.objects.create_user(
            email='agent3@test.com',
            password='test123',
            first_name='Agent',
            last_name='Level3'
        )
        agent3 = Agent.objects.create(
            user=user3,
            parent_agent=agent2,
            tier_level=0,
            status='active'
        )

        self.stdout.write(self.success_message(
            f'Created 3-level agent hierarchy:\n'
            f'L1: {agent1.id}\n'
            f'L2: {agent2.id}\n'
            f'L3: {agent3.id}'
        ))
```

### Run the Command
```bash
python manage.py create_test_agents
```

### Test Commission Calculation

```bash
# 1. Create a transaction with the L3 agent
curl -X POST http://localhost:7000/api/v1/transactions/transactions/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "customer": "customer-uuid",
    "product": "product-uuid",
    "agent": "agent3-uuid",
    "amount": "100.00",
    "transaction_type": "sale",
    "status": "completed"
  }'

# 2. Calculate commissions
curl -X POST http://localhost:7000/api/v1/transactions/transactions/{transaction-id}/calculate_commissions/ \
  -H "Authorization: Bearer YOUR_TOKEN"

# 3. View commissions (should see 3 records)
curl http://localhost:7000/api/v1/commissions/commissions/ \
  -H "Authorization: Bearer YOUR_TOKEN"

# Expected result:
# - Agent 3 (L1): $10.00 (10%)
# - Agent 2 (L2): $5.00 (5%)
# - Agent 1 (L3): $2.00 (2%)
```

---

## Debugging Tips

### View Django Error Pages in Detail

```bash
# Add to your curl commands for HTML errors:
curl -s http://localhost:7000/api/v1/subscriptions/ \
  -H "Authorization: Bearer YOUR_TOKEN" > error.html

# Open error.html in browser to see full Django debug page
```

### Check Backend Logs

```bash
# If running with docker-compose:
docker-compose logs -f backend

# If running directly:
# Check terminal where you ran: python manage.py runserver
```

### Enable Django Debug Toolbar

```python
# Add to INSTALLED_APPS in settings.py
'debug_toolbar',

# Add to MIDDLEWARE
'debug_toolbar.middleware.DebugToolbarMiddleware',

# Configure
INTERNAL_IPS = ['127.0.0.1']

# Access at: http://localhost:7000/__debug__/
```

---

## Quick Health Check Script

```bash
#!/bin/bash
# save as: check_api_health.sh

TOKEN="your-access-token-here"
BASE_URL="http://localhost:7000"

echo "Checking API Health..."

# Health endpoints
echo -n "Health: "
curl -s "$BASE_URL/api/v1/core/health/" | grep -q "healthy" && echo "✓" || echo "✗"

echo -n "Database: "
curl -s "$BASE_URL/api/v1/core/ready/" | grep -q "ready" && echo "✓" || echo "✗"

# Critical endpoints
echo -n "Subscriptions: "
STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/api/v1/subscriptions/" -H "Authorization: Bearer $TOKEN")
[ "$STATUS" = "200" ] && echo "✓" || echo "✗ ($STATUS)"

echo -n "Audit Logs: "
STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/api/v1/audit/logs/" -H "Authorization: Bearer $TOKEN")
[ "$STATUS" = "200" ] && echo "✓" || echo "✗ ($STATUS)"

echo -n "Products: "
STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/api/v1/products/products/" -H "Authorization: Bearer $TOKEN")
[ "$STATUS" = "200" ] && echo "✓" || echo "✗ ($STATUS)"

echo -n "Commissions: "
STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/api/v1/commissions/commissions/" -H "Authorization: Bearer $TOKEN")
[ "$STATUS" = "200" ] && echo "✓" || echo "✗ ($STATUS)"
```

---

## Summary Checklist

### Before Production Deployment

- [ ] Fix subscription user_type error
- [ ] Create and apply audit migrations
- [ ] Document product_type field
- [ ] Optimize slow customer endpoints (add indexes)
- [ ] Test multi-level commission calculation
- [ ] Add integration tests for critical workflows
- [ ] Load test with 100+ concurrent users
- [ ] Set up monitoring and alerting
- [ ] Create backup and recovery procedures
- [ ] Document all API endpoints
- [ ] Create Postman collection for testing
- [ ] Set up rate limiting
- [ ] Enable audit logging
- [ ] Review security settings

### Files Modified During Testing

Created:
- `/mnt/d/scripts_path/reanalytics/backend/api_test_comprehensive.py`
- `/mnt/d/scripts_path/reanalytics/backend/api_test_workflow.py`
- `/mnt/d/scripts_path/reanalytics/backend/api_test_complete.py`
- `/mnt/d/scripts_path/reanalytics/backend/API_TEST_REPORT.md`
- `/mnt/d/scripts_path/reanalytics/backend/QUICK_FIXES.md`
- `/mnt/d/scripts_path/reanalytics/backend/api_test_report_*.json`

Database:
- Created 1 customer record
- Created 1 product category
- Created 1 agent (from existing user)

---

**Next Steps:**
1. Apply the critical fixes above
2. Re-run the test suite: `python api_test_comprehensive.py`
3. Verify all endpoints return 200/201
4. Test commission workflow with multi-level agents
5. Deploy to staging environment for further testing
