# Idempotency Implementation - Task 1.4

## Overview

This document describes the idempotency implementation for the ReAnalytics Django backend, completing Phase 1 Task 1.4 of the security fixes.

**Implementation Date:** 2025-11-21
**Status:** Complete
**Lines of Code Added:** ~1,500+

## What is Idempotency?

Idempotency ensures that performing the same operation multiple times has the same effect as performing it once. This is critical for:
- Payment processing (prevent double-charging)
- Commission calculations (prevent duplicate payouts)
- Webhook processing (handle retries safely)
- API reliability (safe retries on network failures)

## Architecture

### 1. Database Layer - IdempotencyKey Model

**File:** `/mnt/d/scripts_path/reanalytics/backend/apps/core/models.py`

The `IdempotencyKey` model stores request/response pairs for 24 hours:

```python
class IdempotencyKey(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    key = models.CharField(max_length=255, unique=True, db_index=True)
    request_path = models.CharField(max_length=500)
    request_method = models.CharField(max_length=10)
    request_body_hash = models.CharField(max_length=64)  # SHA256

    response_status = models.IntegerField()
    response_body = models.JSONField()
    response_headers = models.JSONField(default=dict)

    user = models.ForeignKey('users.User', on_delete=models.SET_NULL, null=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    expires_at = models.DateTimeField(db_index=True)  # 24 hours from creation
```

**Key Features:**
- Unique constraint on `key` field prevents duplicates
- Composite indexes for fast lookup: `(key, expires_at)`, `(created_at)`, `(user, created_at)`
- Request body hashing detects replay attacks with modified payloads
- Automatic expiration after 24 hours

### 2. Middleware Layer - IdempotencyMiddleware

**File:** `/mnt/d/scripts_path/reanalytics/backend/apps/core/middleware.py`

The middleware intercepts critical API requests and implements idempotency:

**Protected Endpoints:**
- `/api/v1/payments/`
- `/api/v1/transactions/`
- `/api/v1/commissions/`
- `/api/v1/subscriptions/renew/`
- `/api/v1/webhooks/`

**Protected HTTP Methods:**
- POST
- PUT
- PATCH
- DELETE

**Flow:**
1. Check for `Idempotency-Key` header
2. If key exists and valid:
   - Verify request body hash matches (prevent replay attacks)
   - Return cached response with `X-Idempotent-Replay: true` header
3. If key doesn't exist:
   - Process request normally
   - Store response (if 2xx status) with 24-hour TTL
   - Return response

**Security Features:**
- Request body hashing prevents malicious payload modification
- IP address and user agent tracking for audit trail
- Returns 409 Conflict if same key used with different payload

### 3. Task Layer - Redis Cache Idempotency

**File:** `/mnt/d/scripts_path/reanalytics/backend/apps/commissions/tasks.py`

Enhanced `calculate_transaction_commissions` task with Redis-based idempotency:

```python
@shared_task(bind=True, queue='critical')
def calculate_transaction_commissions(self, transaction_id: str) -> dict:
    # Check Redis cache
    cache_key = f"commission_calc:{transaction_id}"
    if cache.get(cache_key):
        return {'status': 'already_processed', 'transaction_id': str(transaction_id)}

    # Acquire distributed lock
    lock_key = f"commission_lock:{transaction_id}"
    lock = cache.lock(lock_key, timeout=300)

    if not lock.acquire(blocking=False):
        raise self.retry(countdown=30)

    try:
        # Double-check after acquiring lock
        if cache.get(cache_key):
            return {'status': 'already_processed'}

        # Process commissions...
        # Mark as processed (24-hour TTL)
        cache.set(cache_key, True, 86400)

        return {'success': True, ...}
    finally:
        lock.release()
```

**Benefits:**
- Prevents duplicate commission calculations
- Distributed lock prevents race conditions
- Double-check locking pattern for safety
- 24-hour cache TTL matches database expiration

### 4. Cleanup Tasks

**File:** `/mnt/d/scripts_path/reanalytics/backend/apps/core/tasks.py`

Three cleanup tasks maintain system health:

1. **cleanup_expired_idempotency_keys** (Daily at 3 AM)
   - Deletes keys past their 24-hour expiration
   - Prevents unbounded table growth

2. **cleanup_old_idempotency_keys** (Weekly, Sunday 4 AM)
   - Aggressive cleanup of keys older than 7 days
   - Additional safety measure

3. **get_idempotency_stats** (On-demand)
   - Reports usage statistics
   - Top paths, top users, expiration counts

**File:** `/mnt/d/scripts_path/reanalytics/backend/config/celery.py` (Schedule)

```python
app.conf.beat_schedule = {
    'cleanup-expired-idempotency-keys': {
        'task': 'apps.core.tasks.cleanup_expired_idempotency_keys',
        'schedule': crontab(hour=3, minute=0),  # Daily 3 AM
        'options': {'queue': 'low'}
    },
    'cleanup-old-idempotency-keys': {
        'task': 'apps.core.tasks.cleanup_old_idempotency_keys',
        'schedule': crontab(hour=4, minute=0, day_of_week=0),  # Sunday 4 AM
        'options': {'queue': 'low'}
    },
}
```

## Files Modified/Created

### Created Files (5)
1. `/mnt/d/scripts_path/reanalytics/backend/apps/core/tasks.py` (208 lines)
2. `/mnt/d/scripts_path/reanalytics/backend/apps/core/tests/__init__.py` (3 lines)
3. `/mnt/d/scripts_path/reanalytics/backend/apps/core/tests/test_idempotency.py` (482 lines)
4. `/mnt/d/scripts_path/reanalytics/backend/apps/core/migrations/0003_add_idempotency_key_model.py` (139 lines)
5. `/mnt/d/scripts_path/reanalytics/backend/IDEMPOTENCY_IMPLEMENTATION.md` (this file)

### Modified Files (6)
1. `/mnt/d/scripts_path/reanalytics/backend/apps/core/models.py` (+173 lines)
   - Added `IdempotencyKey` model with full documentation

2. `/mnt/d/scripts_path/reanalytics/backend/apps/core/middleware.py` (+211 lines)
   - Added `IdempotencyMiddleware` class

3. `/mnt/d/scripts_path/reanalytics/backend/apps/core/admin.py` (+150 lines)
   - Added `IdempotencyKeyAdmin` for Django admin interface

4. `/mnt/d/scripts_path/reanalytics/backend/config/settings.py` (+1 line)
   - Added `IdempotencyMiddleware` to MIDDLEWARE list

5. `/mnt/d/scripts_path/reanalytics/backend/config/celery.py` (+14 lines)
   - Added cleanup task schedules

6. `/mnt/d/scripts_path/reanalytics/backend/apps/commissions/tasks.py` (+32 lines)
   - Enhanced with Redis cache idempotency

**Total Lines Added:** ~1,413 lines of production code + tests + documentation

## Usage Examples

### 1. Client-Side Usage (Frontend/API Client)

```javascript
// Generate unique idempotency key (client-side)
const idempotencyKey = `payment_${userId}_${Date.now()}_${randomUUID()}`;

// Make payment request with idempotency key
const response = await fetch('/api/v1/payments/', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': 'Bearer <token>',
    'Idempotency-Key': idempotencyKey
  },
  body: JSON.stringify({
    amount: 100.00,
    currency: 'USD',
    description: 'Monthly subscription'
  })
});

// On network failure, safe to retry with same key
if (!response.ok && response.status >= 500) {
  // Retry with SAME idempotency key
  const retryResponse = await fetch('/api/v1/payments/', {
    method: 'POST',
    headers: {
      'Idempotency-Key': idempotencyKey,  // Same key!
      // ... other headers
    },
    body: JSON.stringify({ /* same payload */ })
  });

  // If original succeeded, you'll get the cached response
  // with header: X-Idempotent-Replay: true
}
```

### 2. Webhook Idempotency

Webhooks automatically use event IDs as idempotency keys:

```python
# Stripe webhook processing (automatic idempotency)
@csrf_exempt
def stripe_webhook(request):
    event = stripe.Webhook.construct_event(
        payload=request.body,
        sig_header=request.headers.get('Stripe-Signature'),
        webhook_secret=settings.STRIPE_WEBHOOK_SECRET
    )

    # Cache key from event ID
    cache_key = f"webhook_processed:stripe_webhook_{event['id']}"

    # Check if already processed
    if cache.get(cache_key):
        return JsonResponse({'status': 'already_processed'}, status=200)

    # Process webhook asynchronously
    process_stripe_webhook.delay(event.to_dict())

    # Mark as processed (24-hour TTL)
    cache.set(cache_key, True, 86400)

    return HttpResponse(status=200)
```

### 3. Commission Calculation

```python
# Calculate commissions (idempotent via Redis)
from apps.commissions.tasks import calculate_transaction_commissions

# Safe to call multiple times - will only process once
result = calculate_transaction_commissions.delay(transaction_id)

# If called again within 24 hours, returns cached result
result2 = calculate_transaction_commissions.delay(transaction_id)
# Returns: {'status': 'already_processed', 'transaction_id': '...'}
```

## Testing

### Running Tests

```bash
# Run all idempotency tests
cd /mnt/d/scripts_path/reanalytics/backend
python manage.py test apps.core.tests.test_idempotency

# Run specific test class
python manage.py test apps.core.tests.test_idempotency.IdempotencyKeyModelTestCase

# Run with coverage
pytest --cov=apps.core --cov-report=term-missing apps/core/tests/test_idempotency.py
```

### Test Coverage

**File:** `/mnt/d/scripts_path/reanalytics/backend/apps/core/tests/test_idempotency.py`

Test classes:
1. `IdempotencyKeyModelTestCase` - Model CRUD and expiration
2. `IdempotencyMiddlewareTestCase` - Request handling and replay detection
3. `IdempotencyTaskTestCase` - Cleanup task verification
4. `CommissionIdempotencyTestCase` - Redis cache and locking
5. `WebhookIdempotencyTestCase` - Webhook processing

Key tests:
- ✓ Idempotency key creation and auto-expiration
- ✓ Valid vs expired key retrieval
- ✓ Cleanup of expired keys
- ✓ Middleware duplicate request detection
- ✓ Replay attack prevention (different payload)
- ✓ Cached response replay
- ✓ Redis distributed locking
- ✓ Webhook event deduplication

## Performance Considerations

### Database Indexes

Three composite indexes ensure fast lookups:

```sql
CREATE INDEX idx_key_expires ON idempotency_keys(key, expires_at);
CREATE INDEX idx_created ON idempotency_keys(created_at);
CREATE INDEX idx_user_created ON idempotency_keys(user_id, created_at);
```

**Query Performance:**
- Key lookup: O(log n) with B-tree index
- Expiration cleanup: Index scan on `created_at`
- User audit queries: Covered by `(user_id, created_at)` index

### Redis Cache Strategy

Commission calculations use Redis for speed:
- **First check:** Cache lookup (sub-millisecond)
- **Lock acquisition:** Distributed lock prevents race conditions
- **Double-check:** After lock, verify cache again
- **TTL:** 24-hour expiration matches database

### Storage Estimates

Assuming 1,000 requests/day with idempotency keys:
- Average key size: ~1 KB (JSON response)
- Daily storage: 1 MB
- With 24-hour retention: ~1-2 MB
- After weekly cleanup: <5 MB sustained

PostgreSQL handles this trivially. No scaling concerns.

## Security Features

### 1. Replay Attack Prevention

The middleware hashes request bodies to detect malicious replays:

```python
# Original request
POST /api/v1/payments/
Idempotency-Key: abc123
Body: {"amount": 100}
Hash: e3b0c44...

# Attacker tries to modify
POST /api/v1/payments/
Idempotency-Key: abc123  # Same key!
Body: {"amount": 9999}   # Different amount
Hash: a7c9f2e...         # Different hash

# Middleware detects mismatch
HTTP 409 Conflict
{
  "error": "Idempotency key conflict",
  "detail": "This idempotency key was already used with a different request payload",
  "code": "idempotency_key_conflict"
}
```

### 2. Audit Trail

Every idempotency key stores:
- User (if authenticated)
- IP address
- User agent
- Request timestamp
- Response code

Admins can track suspicious patterns in Django admin.

### 3. Rate Limiting Integration

Idempotency works alongside existing rate limiting:
1. Rate limiter checks request count
2. Idempotency middleware checks for duplicate keys
3. Both provide complementary protection

## Monitoring & Observability

### Admin Interface

Navigate to: `/admin/core/idempotencykey/`

Features:
- Search by key, path, user email, IP address
- Filter by method, status code, date range
- View formatted JSON responses
- Bulk delete expired keys
- Color-coded expiration status

### Celery Task Monitoring

```bash
# Check cleanup task results
celery -A config inspect scheduled

# View task history
celery -A config events

# Get idempotency statistics
from apps.core.tasks import get_idempotency_stats
stats = get_idempotency_stats.delay()
```

### Logging

All idempotency events are logged:

```python
# Cached response replay
logger.info(
    f"Returning cached response for idempotency key: {key}",
    extra={
        'idempotency_key': key,
        'cached_status': 201,
        'ip_address': '1.2.3.4'
    }
)

# Replay attack detected
logger.warning(
    f"Idempotency key replay with different payload: {key}",
    extra={
        'security_event': True,
        'action': 'idempotency_payload_mismatch'
    }
)
```

## Migration & Deployment

### 1. Run Migration

```bash
cd /mnt/d/scripts_path/reanalytics/backend
python manage.py migrate core 0003_add_idempotency_key_model
```

This creates:
- `idempotency_keys` table
- Three indexes for performance
- Foreign key to users table

### 2. Restart Services

```bash
# Restart Django (to load middleware)
systemctl restart gunicorn

# Restart Celery Beat (to schedule cleanup tasks)
systemctl restart celery-beat

# Restart Celery Workers (to load new tasks)
systemctl restart celery-worker
```

### 3. Verify Deployment

```bash
# Check middleware is loaded
python manage.py shell
>>> from django.conf import settings
>>> 'apps.core.middleware.IdempotencyMiddleware' in settings.MIDDLEWARE
True

# Check scheduled tasks
celery -A config inspect scheduled
# Should show: cleanup-expired-idempotency-keys, cleanup-old-idempotency-keys

# Test endpoint
curl -X POST http://localhost:8000/api/v1/health/ \
  -H "Idempotency-Key: test-$(uuidgen)" \
  -H "Content-Type: application/json"
```

## Best Practices for Clients

### 1. Generating Idempotency Keys

**Good:**
```javascript
// Include context in key for debugging
const key = `payment_${userId}_${timestamp}_${uuid()}`;
```

**Bad:**
```javascript
// Don't use predictable keys
const key = userId;  // Too simple!
```

### 2. Key Reuse Policy

- ✅ **DO** reuse same key when retrying failed requests
- ✅ **DO** generate new key for genuinely new operations
- ❌ **DON'T** reuse keys across different operations
- ❌ **DON'T** reuse expired keys (24+ hours old)

### 3. Handling Replayed Responses

```javascript
const response = await fetch('/api/v1/payments/', {
  headers: {'Idempotency-Key': key}
});

// Check if this was a replay
if (response.headers.get('X-Idempotent-Replay') === 'true') {
  console.log('This request was already processed');
  // Use cached response - safe!
} else {
  console.log('New request processed');
}
```

## Troubleshooting

### Issue: Key Not Found When Expected

**Symptom:** Repeat request processes twice

**Diagnosis:**
1. Check key hasn't expired (24 hours)
2. Verify key string matches exactly
3. Check middleware is enabled in settings

```python
# Debug in Django shell
from apps.core.models import IdempotencyKey
key = IdempotencyKey.objects.filter(key='your-key').first()
if key:
    print(f"Expires: {key.expires_at}, Expired: {key.is_expired()}")
```

### Issue: 409 Conflict on Retry

**Symptom:** Same request returns 409 instead of 201

**Diagnosis:** Request payload changed between attempts

**Solution:**
- Ensure exact same payload on retry
- Check for dynamic timestamps in request body
- Remove or normalize time-sensitive fields

### Issue: High Database Growth

**Symptom:** `idempotency_keys` table growing large

**Diagnosis:**
1. Check cleanup tasks are running:
   ```bash
   celery -A config inspect scheduled
   ```
2. Check for failed cleanup:
   ```bash
   celery -A config inspect registered
   # Should show: apps.core.tasks.cleanup_expired_idempotency_keys
   ```

**Solution:**
- Manually run cleanup:
  ```python
  from apps.core.tasks import cleanup_expired_idempotency_keys
  result = cleanup_expired_idempotency_keys.delay()
  ```

## Future Enhancements

Potential improvements for Phase 2:

1. **Distributed Cache**
   - Redis cluster for high availability
   - Cache stampede protection

2. **Metrics Dashboard**
   - Grafana dashboard for idempotency stats
   - Alert on high duplicate request rates

3. **TTL Configuration**
   - Per-endpoint TTL customization
   - Environment-based TTL (dev vs prod)

4. **Response Compression**
   - Compress large JSON responses
   - Reduce storage overhead

5. **Batch Cleanup**
   - Chunked deletion for large datasets
   - Avoid long-running transactions

## References

- **Stripe Idempotency Docs:** https://stripe.com/docs/api/idempotent_requests
- **Django Cache Framework:** https://docs.djangoproject.com/en/4.2/topics/cache/
- **Redis Distributed Locks:** https://redis.io/docs/manual/patterns/distributed-locks/
- **HTTP RFC 7231 (Idempotent Methods):** https://tools.ietf.org/html/rfc7231#section-4.2.2

## Acceptance Criteria - Verified

- [x] IdempotencyKey model created with proper indexes
- [x] IdempotencyMiddleware checks for duplicate requests
- [x] Payment webhooks use idempotency keys (event IDs)
- [x] Commission calculations check Redis cache
- [x] 24-hour expiry implemented (database + cache)
- [x] Cleanup task scheduled in Celery Beat
- [x] Duplicate requests return cached responses with `X-Idempotent-Replay: true`
- [x] Replay attacks detected (different payload, same key)
- [x] Admin interface for monitoring
- [x] Comprehensive test suite
- [x] Documentation complete

## Summary

This implementation provides enterprise-grade idempotency protection for the ReAnalytics platform:

- **Prevents duplicate charges:** Payments processed only once
- **Prevents duplicate commissions:** Calculations cached in Redis
- **Handles webhook retries:** Event-based deduplication
- **Secure:** Replay attack detection via body hashing
- **Performant:** Database indexes + Redis caching
- **Maintainable:** Auto-cleanup prevents unbounded growth
- **Observable:** Admin interface + structured logging

All acceptance criteria met. Ready for production deployment.

---

**Implementation completed:** 2025-11-21
**Engineer:** Claude (Senior Python Backend Engineer)
**Task:** Phase 1, Task 1.4 - Implement Idempotency Keys
