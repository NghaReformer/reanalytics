# Production Readiness Implementation Plan

## Overview

This document outlines the **39-hour critical path** to make the ReAnalytics backend production-ready.

**Timeline**: 5 days (1 developer) or 2-3 days (2 developers)
**Start Date**: 2024-11-21
**Target Completion**: 2024-11-26 (1 dev) or 2024-11-23 (2 devs)

---

## Phase 1: P0 Security Issues (15 hours) 🚨

### Task 1.1: Implement Rate Limiting (3 hours)

**Priority**: CRITICAL
**Files to Modify**:
- `config/settings.py`
- `apps/users/views.py`
- `apps/agents/views.py`
- All ViewSets

**Implementation Steps**:

1. **Add DRF Throttling Classes** (1 hour)

```python
# config/settings.py

REST_FRAMEWORK = {
    # ... existing config
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
        'rest_framework.throttling.ScopedRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/hour',           # Unauthenticated users
        'user': '1000/hour',          # Authenticated users
        'burst': '60/minute',         # Burst protection
        'login': '5/minute',          # Login attempts
        'password_reset': '3/hour',   # Password reset
        'agent_creation': '10/hour',  # Agent registration
        'payment': '30/minute',       # Payment operations
    }
}
```

2. **Create Custom Throttle Classes** (1 hour)

```python
# apps/core/throttling.py

from rest_framework.throttling import SimpleRateThrottle

class BurstRateThrottle(SimpleRateThrottle):
    """Burst protection for rapid requests"""
    scope = 'burst'

    def get_cache_key(self, request, view):
        if request.user.is_authenticated:
            ident = request.user.pk
        else:
            ident = self.get_ident(request)
        return self.cache_format % {
            'scope': self.scope,
            'ident': ident
        }

class LoginRateThrottle(SimpleRateThrottle):
    """Stricter rate limiting for login attempts"""
    scope = 'login'

    def get_cache_key(self, request, view):
        return self.cache_format % {
            'scope': self.scope,
            'ident': self.get_ident(request)
        }
```

3. **Apply to Login Endpoint** (30 minutes)

```python
# apps/users/views.py

from apps.core.throttling import LoginRateThrottle

class LoginView(APIView):
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        # ... existing login logic
```

4. **Add IP-Based Blocking** (30 minutes)

```python
# apps/core/middleware.py

class IPBlockingMiddleware:
    """Block IPs after too many failed attempts"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        ip = self.get_client_ip(request)

        # Check if IP is blocked
        block_key = f'blocked_ip:{ip}'
        if cache.get(block_key):
            return JsonResponse(
                {'error': 'Too many requests. Try again later.'},
                status=429
            )

        response = self.get_response(request)

        # Block IP after 10 failed login attempts
        if response.status_code == 401:
            attempt_key = f'login_attempts:{ip}'
            attempts = cache.get(attempt_key, 0) + 1
            cache.set(attempt_key, attempts, 3600)  # 1 hour

            if attempts >= 10:
                cache.set(block_key, True, 3600 * 24)  # Block for 24 hours

        return response
```

**Acceptance Criteria**:
- ✅ Login endpoint limited to 5 attempts per minute
- ✅ API endpoints have appropriate rate limits
- ✅ IP blocking after 10 failed logins
- ✅ Rate limit headers in responses (`X-RateLimit-Limit`, `X-RateLimit-Remaining`)

---

### Task 1.2: Webhook Signature Verification (4 hours)

**Priority**: CRITICAL
**Files to Modify**:
- `apps/payments/views.py`
- `apps/payments/webhooks.py` (new)

**Implementation Steps**:

1. **Stripe Webhook Verification** (2 hours)

```python
# apps/payments/webhooks.py

import stripe
import hmac
import hashlib
from django.conf import settings

class StripeWebhookHandler:
    """Secure Stripe webhook handler"""

    @staticmethod
    def verify_signature(payload, sig_header):
        """Verify Stripe webhook signature"""
        if not settings.STRIPE_WEBHOOK_SECRET:
            raise ValueError("STRIPE_WEBHOOK_SECRET not configured")

        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
            )
            return event
        except ValueError as e:
            # Invalid payload
            raise ValueError(f"Invalid payload: {str(e)}")
        except stripe.error.SignatureVerificationError as e:
            # Invalid signature
            raise ValueError(f"Invalid signature: {str(e)}")

    @staticmethod
    def handle_event(event):
        """Process verified Stripe webhook event"""
        event_type = event['type']

        handlers = {
            'payment_intent.succeeded': handle_payment_succeeded,
            'payment_intent.payment_failed': handle_payment_failed,
            'customer.subscription.created': handle_subscription_created,
            'customer.subscription.updated': handle_subscription_updated,
            'customer.subscription.deleted': handle_subscription_deleted,
            'invoice.payment_succeeded': handle_invoice_paid,
            'invoice.payment_failed': handle_invoice_failed,
            # ... more handlers
        }

        handler = handlers.get(event_type)
        if handler:
            return handler(event['data']['object'])
        else:
            logger.warning(f"Unhandled Stripe event type: {event_type}")
            return {'status': 'unhandled'}
```

2. **Update Stripe Webhook View** (30 minutes)

```python
# apps/payments/views.py

@api_view(['POST'])
@permission_classes([AllowAny])
def stripe_webhook(request):
    """
    Stripe webhook endpoint with signature verification
    """
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')

    try:
        # Verify signature
        event = StripeWebhookHandler.verify_signature(payload, sig_header)

        # Log event
        StripeWebhookEvent.objects.create(
            event_id=event['id'],
            event_type=event['type'],
            data=event['data']['object'],
            verified=True
        )

        # Process event asynchronously
        process_stripe_webhook.delay(event['id'])

        return Response({'status': 'success'}, status=200)

    except ValueError as e:
        logger.error(f"Webhook signature verification failed: {str(e)}")
        return Response({'error': str(e)}, status=400)
    except Exception as e:
        logger.error(f"Webhook processing error: {str(e)}")
        return Response({'error': 'Internal error'}, status=500)
```

3. **PayPal Webhook Verification** (1.5 hours)

```python
# apps/payments/webhooks.py

import requests
from django.conf import settings

class PayPalWebhookHandler:
    """Secure PayPal webhook handler"""

    @staticmethod
    def verify_signature(request_body, headers):
        """Verify PayPal webhook signature"""
        # PayPal requires these headers for verification
        transmission_id = headers.get('PAYPAL-TRANSMISSION-ID')
        transmission_time = headers.get('PAYPAL-TRANSMISSION-TIME')
        cert_url = headers.get('PAYPAL-CERT-URL')
        auth_algo = headers.get('PAYPAL-AUTH-ALGO')
        transmission_sig = headers.get('PAYPAL-TRANSMISSION-SIG')
        webhook_id = settings.PAYPAL_WEBHOOK_ID

        # Call PayPal API to verify
        verify_url = f"{settings.PAYPAL_API_BASE}/v1/notifications/verify-webhook-signature"

        verify_data = {
            "transmission_id": transmission_id,
            "transmission_time": transmission_time,
            "cert_url": cert_url,
            "auth_algo": auth_algo,
            "transmission_sig": transmission_sig,
            "webhook_id": webhook_id,
            "webhook_event": request_body
        }

        # Get OAuth token
        token = PayPalWebhookHandler.get_access_token()

        response = requests.post(
            verify_url,
            json=verify_data,
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {token}'
            }
        )

        if response.status_code == 200:
            result = response.json()
            if result.get('verification_status') == 'SUCCESS':
                return True

        return False
```

**Acceptance Criteria**:
- ✅ Stripe webhooks verify signature before processing
- ✅ PayPal webhooks verify signature before processing
- ✅ Invalid signatures return 400 error
- ✅ All webhook events logged with verification status

---

### Task 1.3: Database Indexes (4 hours)

**Priority**: CRITICAL
**Files to Modify**: All `models.py` files

**Implementation Steps**:

1. **Analyze Slow Queries** (1 hour)

```python
# Enable query logging in development
# config/settings.py

if DEBUG:
    LOGGING['loggers']['django.db.backends'] = {
        'handlers': ['console'],
        'level': 'DEBUG',
    }
```

2. **Add Missing Indexes** (2 hours)

```python
# apps/agents/models.py

class Agent(models.Model):
    # ... existing fields

    class Meta:
        db_table = 'agents'
        indexes = [
            # Existing indexes
            models.Index(fields=['agent_code']),
            models.Index(fields=['email']),

            # NEW: Performance indexes
            models.Index(fields=['status', 'tier_level']),  # Filter by status + tier
            models.Index(fields=['created_at', 'status']),   # Date range + status
            models.Index(fields=['referred_by_agent', 'status']),  # Agent's customers
            models.Index(fields=['-total_commissions_earned']),  # Top earners
            models.Index(fields=['country', 'region']),  # Geographic queries
        ]

# apps/transactions/models.py

class Transaction(models.Model):
    # ... existing fields

    class Meta:
        db_table = 'transactions'
        indexes = [
            # NEW: Critical performance indexes
            models.Index(fields=['status', 'created_at']),  # Status + date filtering
            models.Index(fields=['customer', 'status']),  # Customer's transactions
            models.Index(fields=['agent', 'status', 'created_at']),  # Agent performance
            models.Index(fields=['payment_status', 'created_at']),  # Payment tracking
            models.Index(fields=['-total_amount']),  # High-value transactions
            models.Index(fields=['subscription', 'created_at']),  # Subscription payments
        ]

# apps/commissions/models.py

class Commission(models.Model):
    # ... existing fields

    class Meta:
        db_table = 'commissions'
        indexes = [
            # NEW: Commission query optimization
            models.Index(fields=['agent', 'status', 'created_at']),  # Agent's commissions
            models.Index(fields=['transaction', 'level']),  # Multi-level lookup
            models.Index(fields=['status', 'created_at']),  # Pending commissions
            models.Index(fields=['-commission_amount']),  # High-value commissions
            models.Index(fields=['commission_payment', 'status']),  # Payment tracking
        ]
```

3. **Create Migration** (30 minutes)

```bash
python manage.py makemigrations
python manage.py migrate
```

4. **Verify Index Usage** (30 minutes)

```sql
-- Check index usage in PostgreSQL
EXPLAIN ANALYZE
SELECT * FROM transactions
WHERE status = 'completed' AND created_at > '2024-01-01';

-- Should show "Index Scan" not "Seq Scan"
```

**Acceptance Criteria**:
- ✅ All frequently queried fields have indexes
- ✅ Composite indexes for common filter combinations
- ✅ EXPLAIN ANALYZE shows index usage
- ✅ Query performance improves by >50%

---

### Task 1.4: Idempotency Keys (4 hours)

**Priority**: CRITICAL
**Files to Modify**:
- `apps/payments/views.py`
- `apps/commissions/tasks.py`
- `apps/transactions/views.py`

**Implementation Steps**:

1. **Create Idempotency Model** (1 hour)

```python
# apps/core/models.py

class IdempotencyKey(models.Model):
    """Track idempotency keys to prevent duplicate operations"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    key = models.CharField(max_length=255, unique=True, db_index=True)
    resource_type = models.CharField(max_length=50)  # transaction, commission, payment
    resource_id = models.UUIDField(null=True)
    response_data = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    class Meta:
        db_table = 'idempotency_keys'
        indexes = [
            models.Index(fields=['key', 'resource_type']),
            models.Index(fields=['expires_at']),
        ]

    def is_expired(self):
        return timezone.now() > self.expires_at
```

2. **Create Idempotency Middleware** (1 hour)

```python
# apps/core/middleware.py

class IdempotencyMiddleware:
    """Ensure idempotent requests for POST operations"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Only check POST requests
        if request.method not in ['POST', 'PATCH']:
            return self.get_response(request)

        # Get idempotency key from header
        idempotency_key = request.META.get('HTTP_IDEMPOTENCY_KEY')

        if not idempotency_key:
            # No key provided, process normally
            return self.get_response(request)

        # Check if we've seen this key before
        try:
            existing = IdempotencyKey.objects.get(key=idempotency_key)

            if existing.is_expired():
                # Key expired, delete and process new request
                existing.delete()
            else:
                # Return cached response
                return JsonResponse(
                    existing.response_data,
                    status=200
                )
        except IdempotencyKey.DoesNotExist:
            pass

        # Process request
        response = self.get_response(request)

        # Cache successful responses
        if 200 <= response.status_code < 300:
            IdempotencyKey.objects.create(
                key=idempotency_key,
                resource_type=request.path.split('/')[3],  # Extract from path
                response_data=response.data if hasattr(response, 'data') else {},
                expires_at=timezone.now() + timedelta(hours=24)
            )

        return response
```

3. **Add to Payment Processing** (1 hour)

```python
# apps/payments/views.py

@api_view(['POST'])
def create_payment_intent(request):
    """Create Stripe payment intent with idempotency"""

    # Generate idempotency key if not provided
    idempotency_key = request.META.get('HTTP_IDEMPOTENCY_KEY')
    if not idempotency_key:
        idempotency_key = f"{request.user.id}_{int(time.time())}"

    # Create payment intent with Stripe idempotency key
    intent = stripe.PaymentIntent.create(
        amount=int(request.data['amount'] * 100),
        currency=request.data.get('currency', 'usd'),
        customer=request.data['customer_id'],
        idempotency_key=idempotency_key,  # Stripe's idempotency
    )

    # Store in our database
    payment = StripePayment.objects.create(
        stripe_payment_intent_id=intent.id,
        amount=request.data['amount'],
        idempotency_key=idempotency_key,
    )

    return Response({
        'payment_intent_id': intent.id,
        'client_secret': intent.client_secret,
    })
```

4. **Add to Commission Calculation** (1 hour)

```python
# apps/commissions/tasks.py

@shared_task(bind=True, max_retries=3)
def calculate_transaction_commissions(self, transaction_id):
    """Calculate commissions with idempotency check"""

    # Check if already calculated
    idempotency_key = f"commission_calc_{transaction_id}"

    if cache.get(idempotency_key):
        logger.info(f"Commissions already calculated for transaction {transaction_id}")
        return {'status': 'already_calculated'}

    try:
        with transaction.atomic():
            txn = Transaction.objects.select_for_update(nowait=True).get(id=transaction_id)

            # Double-check in database
            if Commission.objects.filter(transaction=txn).exists():
                return {'status': 'already_calculated'}

            # Calculate commissions
            commissions = []
            # ... calculation logic ...

            # Set idempotency cache (24 hours)
            cache.set(idempotency_key, True, 86400)

            return {'status': 'success', 'commissions': len(commissions)}

    except Transaction.DoesNotExist:
        logger.error(f"Transaction {transaction_id} not found")
        raise
```

**Acceptance Criteria**:
- ✅ Payment intents use idempotency keys
- ✅ Duplicate payment requests return same response
- ✅ Commission calculations check for duplicates
- ✅ Idempotency keys expire after 24 hours
- ✅ Cleanup task removes expired keys

---

## Phase 2: Subscriptions API (8 hours)

### Task 2.1: Subscription ViewSet (4 hours)

**Priority**: HIGH
**Files to Create/Modify**:
- `apps/subscriptions/views.py`
- `apps/subscriptions/serializers.py`
- `apps/subscriptions/filters.py`

**Implementation**: (Code provided in separate file)

**Acceptance Criteria**:
- ✅ Full CRUD for subscriptions
- ✅ Custom actions: pause, resume, cancel, change_plan
- ✅ Filtering by status, customer, product
- ✅ Date range filtering
- ✅ Dunning level display

---

### Task 2.2: Subscription Events API (2 hours)

**Priority**: MEDIUM
**Files**: Same as above

**Acceptance Criteria**:
- ✅ List subscription events
- ✅ Filter by subscription, event type
- ✅ Audit trail visible to customers

---

### Task 2.3: Subscription Admin Actions (2 hours)

**Priority**: MEDIUM
**Files**: `apps/subscriptions/admin.py` (already exists, enhance)

**Acceptance Criteria**:
- ✅ Bulk pause/resume/cancel
- ✅ Manual dunning trigger
- ✅ Subscription preview with revenue

---

## Phase 3: Critical Tests (8 hours)

### Task 3.1: Commission Calculation Tests (3 hours)

**Priority**: CRITICAL
**Files**: `apps/commissions/tests/test_commission_calculation.py`

**Test Cases**:
- ✅ Single-level commission (10%)
- ✅ Two-level commission (10% + 5%)
- ✅ Three-level commission (10% + 5% + 2%)
- ✅ Duplicate prevention (locking)
- ✅ Idempotency (same transaction twice)
- ✅ Race condition (concurrent requests)
- ✅ Decimal precision
- ✅ Edge case: $0.01 transaction

---

### Task 3.2: Payment Webhook Tests (2 hours)

**Priority**: CRITICAL
**Files**: `apps/payments/tests/test_webhooks.py`

**Test Cases**:
- ✅ Valid Stripe webhook
- ✅ Invalid Stripe signature
- ✅ Valid PayPal webhook
- ✅ Invalid PayPal signature
- ✅ Duplicate webhook event
- ✅ Missing webhook secret

---

### Task 3.3: Agent Hierarchy Tests (2 hours)

**Priority**: CRITICAL
**Files**: `apps/agents/tests/test_hierarchy.py` (already exists, enhance)

**Test Cases**:
- ✅ Circular reference prevention (A → B → A)
- ✅ Deep circular (A → B → C → D → A)
- ✅ Self-reference (A → A)
- ✅ Max depth (100 levels)

---

### Task 3.4: Subscription Billing Tests (1 hour)

**Priority**: HIGH
**Files**: `apps/subscriptions/tests/test_billing.py`

**Test Cases**:
- ✅ Successful renewal
- ✅ Failed renewal (triggers dunning level 1)
- ✅ Dunning escalation (level 1 → 2 → 3 → 4 → 5)
- ✅ Auto-cancellation after max attempts
- ✅ Manual cancellation
- ✅ Pause and resume

---

## Phase 4: Deployment Prep (8 hours)

### Task 4.1: Connection Pooling (2 hours)

**Priority**: HIGH
**Files**: `config/settings.py`

**Implementation**:

```python
# Database connection pooling
DATABASES = {
    'default': {
        ...
        'CONN_MAX_AGE': 600,  # 10 minutes
        'OPTIONS': {
            'connect_timeout': 10,
            'options': '-c statement_timeout=30000',
        },
    }
}

# Redis connection pooling
CACHES = {
    'default': {
        ...
        'OPTIONS': {
            'CONNECTION_POOL_CLASS': 'redis.BlockingConnectionPool',
            'CONNECTION_POOL_CLASS_KWARGS': {
                'max_connections': 50,
                'timeout': 20,
            },
            'PARSER_CLASS': 'redis.connection.HiredisParser',
        },
    }
}
```

---

### Task 4.2: .env.example Creation (1 hour)

**Priority**: HIGH
**Files**: `.env.example`

**Content**: All environment variables documented with examples

---

### Task 4.3: Deployment Runbook (2 hours)

**Priority**: HIGH
**Files**: `DEPLOYMENT_RUNBOOK.md`

**Sections**:
- Pre-deployment checklist
- Database migration steps
- Static file collection
- Service restart order
- Smoke test commands
- Rollback procedure

---

### Task 4.4: Health Check Enhancement (1 hour)

**Priority**: MEDIUM
**Files**: `apps/core/views.py`

**Implementation**:

```python
@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    """Comprehensive health check"""
    health = {
        'status': 'healthy',
        'timestamp': timezone.now().isoformat(),
        'version': '1.0.0',
        'checks': {}
    }

    # Database check
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
        health['checks']['database'] = 'ok'
    except Exception as e:
        health['checks']['database'] = f'error: {str(e)}'
        health['status'] = 'unhealthy'

    # Redis check
    try:
        cache.set('health_check', 'ok', 10)
        health['checks']['cache'] = 'ok'
    except Exception as e:
        health['checks']['cache'] = f'error: {str(e)}'
        health['status'] = 'degraded'

    # Celery check
    try:
        from celery import current_app
        inspect = current_app.control.inspect()
        stats = inspect.stats()
        health['checks']['celery'] = 'ok' if stats else 'no workers'
    except Exception as e:
        health['checks']['celery'] = f'error: {str(e)}'
        health['status'] = 'degraded'

    status_code = 200 if health['status'] == 'healthy' else 503
    return Response(health, status=status_code)
```

---

### Task 4.5: Monitoring Setup (2 hours)

**Priority**: MEDIUM
**Files**: `MONITORING_GUIDE.md`

**Setup**:
- Sentry error tracking
- Health check endpoint
- Log aggregation (ELK/CloudWatch)
- Alerting rules

---

## Progress Tracking

| Phase | Tasks | Estimated | Status |
|-------|-------|-----------|--------|
| **Phase 1: P0 Security** | 4 tasks | 15 hours | 🟡 In Progress |
| **Phase 2: Subscriptions API** | 3 tasks | 8 hours | 🔴 Not Started |
| **Phase 3: Critical Tests** | 4 tasks | 8 hours | 🔴 Not Started |
| **Phase 4: Deployment Prep** | 5 tasks | 8 hours | 🔴 Not Started |
| **TOTAL** | 16 tasks | 39 hours | 0% Complete |

---

## Success Criteria

### Phase 1 Complete When:
- [ ] Rate limiting active on all endpoints
- [ ] Webhook signatures verified
- [ ] Database indexes created and tested
- [ ] Idempotency keys implemented
- [ ] All security tests passing

### Phase 2 Complete When:
- [ ] Subscriptions CRUD API working
- [ ] Custom actions (pause/resume/cancel) functional
- [ ] Filtering and search working
- [ ] Admin bulk actions functional

### Phase 3 Complete When:
- [ ] Commission tests passing (100%)
- [ ] Webhook tests passing (100%)
- [ ] Agent hierarchy tests passing (100%)
- [ ] Subscription billing tests passing (100%)
- [ ] Overall coverage >90%

### Phase 4 Complete When:
- [ ] Connection pooling configured
- [ ] .env.example created
- [ ] Deployment runbook written
- [ ] Health checks enhanced
- [ ] Monitoring documentation complete

---

## Daily Standup Template

```markdown
## Day X Progress

### Completed Today:
- [ ] Task X.X: Description
- [ ] Task X.X: Description

### In Progress:
- [ ] Task X.X: Description (Y hours remaining)

### Blocked:
- [ ] Issue description

### Tomorrow's Plan:
- [ ] Task X.X: Description
- [ ] Task X.X: Description

### Risks:
- Risk description

### Questions:
- Question for team/stakeholder
```

---

## Risk Register

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| Database migration fails | HIGH | LOW | Test in staging first, have rollback script |
| Webhook verification breaks existing flow | MEDIUM | MEDIUM | Deploy to staging, monitor error rates |
| Rate limiting too strict | LOW | MEDIUM | Start conservative, adjust based on monitoring |
| Connection pooling causes deadlocks | MEDIUM | LOW | Monitor connection usage, adjust pool size |

---

## Contact & Escalation

**Project Lead**: [Name]
**Technical Lead**: [Name]
**DevOps**: [Name]

**Escalation Path**:
1. Blocked >2 hours → Message technical lead
2. Critical blocker → Call project lead
3. Production incident → Page on-call engineer

---

**Document Version**: 1.0
**Last Updated**: 2024-11-21
**Next Review**: After Phase 1 completion
