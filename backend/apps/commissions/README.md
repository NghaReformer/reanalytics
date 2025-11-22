# Commission Services Layer - Race Condition Fix

## Overview

This document describes the commission services layer implementation that fixes race conditions and provides proper transaction handling for all commission operations.

## Problem Statement

The original commission system had several race condition vulnerabilities:

1. **Concurrent Commission Approvals**: Multiple requests could approve the same commission simultaneously
2. **Duplicate Commission Calculations**: Same transaction could be processed multiple times
3. **Payment Creation Race**: Multiple payment creation requests could create duplicate payments
4. **Missing Database Locks**: Direct model operations without proper locking
5. **No Idempotency**: No protection against duplicate API calls

## Solution Architecture

### 1. Services Layer (`services.py`)

A comprehensive business logic layer that handles all commission operations with proper:
- Database locking using `select_for_update(nowait=True)`
- Atomic transactions with `@transaction.atomic`
- Cache-based distributed locking for idempotency
- Comprehensive error handling and logging
- Input validation

#### Key Functions

**Commission Calculation**
```python
calculate_commission(transaction_id, force_recalculation=False)
```
- Acquires distributed lock via Redis cache
- Uses `select_for_update()` on transaction and agents
- Checks for existing commissions (idempotency)
- Creates commission records atomically
- Returns structured result with success/error details

**Commission Approval**
```python
approve_commission(commission_id, approved_by_user, notes="")
approve_commissions_batch(commission_ids, approved_by_user, notes="")
```
- Locks commission records before approval
- Validates status and transaction state
- All approvals in single atomic transaction
- Returns updated commission object

**Payment Creation**
```python
create_commission_payment(agent_id, commission_ids, payment_method, min_payout_threshold)
complete_commission_payment(payment_id, completed_by_user, gateway_transaction_id, notes)
```
- Locks all involved commissions
- Validates minimum payout threshold
- Creates payment and links commissions atomically
- Handles payment completion with proper locking

**Recalculation**
```python
recalculate_agent_commissions(agent_id, date_range, force=False)
```
- Useful for corrections and adjustments
- Deletes pending commissions and recreates
- Optionally handles approved commissions with force flag

### 2. Updated Views (`views.py`)

All view methods now delegate to services layer:

```python
# OLD - Direct model operation (RACE CONDITION)
commission.approve(request.user)

# NEW - Services layer with locking
services.approve_commission(
    commission_id=str(pk),
    approved_by_user=request.user,
    notes=notes
)
```

### 3. Updated Tasks (`tasks.py`)

Celery tasks now use services layer:

```python
# calculate_transaction_commissions task
result = services.calculate_commission(
    transaction_id=transaction_id,
    force_recalculation=False
)
```

### 4. Database Constraints (`0005_add_commission_constraints.py`)

Added database-level protection:

```python
# Unique constraint prevents duplicate commissions
UniqueConstraint(
    fields=['transaction', 'agent', 'level'],
    name='unique_commission_per_transaction_agent_level'
)

# Check constraints ensure data integrity
CheckConstraint(
    check=Q(commission_amount__gte=0),
    name='commission_amount_non_negative'
)
```

## Race Condition Protection Mechanisms

### 1. Database Locking

**Pessimistic Locking** - `select_for_update(nowait=True)`

```python
# Acquire exclusive lock on commission record
commission = Commission.objects.select_for_update(nowait=True).get(pk=commission_id)

# If lock can't be acquired immediately, raises exception
# This prevents blocking and allows for retry logic
```

**Why `nowait=True`?**
- Fails fast instead of blocking
- Allows application-level retry logic
- Prevents deadlocks in distributed systems
- Better for API endpoints (quick response)

### 2. Distributed Locking (Redis Cache)

```python
lock_key = f"commission_lock:{transaction_id}"
lock = cache.lock(lock_key, timeout=300)

if not lock.acquire(blocking=False):
    raise CommissionError("Calculation already in progress")

try:
    # Critical section - only one process can execute
    # ... commission calculation logic ...
finally:
    lock.release()
```

**Why Distributed Locking?**
- Protects across multiple application servers
- Prevents duplicate Celery task execution
- Provides idempotency for API calls
- Works with horizontal scaling

### 3. Idempotency Checks

```python
cache_key = f"commission_calc:{transaction_id}"

# Check if already processed
if cache.get(cache_key):
    return {'already_processed': True}

# ... process ...

# Mark as processed (24-hour TTL)
cache.set(cache_key, True, 86400)
```

### 4. Database Constraints

```sql
-- Unique constraint at database level
ALTER TABLE commissions
ADD CONSTRAINT unique_commission_per_transaction_agent_level
UNIQUE (transaction_id, agent_id, level);

-- Even if application logic fails, database prevents duplicates
```

### 5. Atomic Transactions

```python
@transaction.atomic
def approve_commissions_batch(commission_ids, user):
    # All operations in single transaction
    # Either all succeed or all rollback
    for commission_id in commission_ids:
        commission = Commission.objects.select_for_update().get(pk=commission_id)
        commission.status = 'approved'
        commission.save()
```

## Error Handling Strategy

### Custom Exceptions

```python
CommissionError                  # Base exception
CommissionAlreadyExistsError    # Duplicate commission
CommissionValidationError       # Invalid data
InsufficientCommissionError     # Below minimum threshold
```

### Error Flow

```
API Request
    ↓
Try to acquire lock
    ↓ (lock acquired)
Validate data
    ↓ (valid)
Execute business logic
    ↓ (success)
Commit transaction
    ↓
Return success response

(If any step fails)
    ↓
Rollback transaction
    ↓
Release lock
    ↓
Log error
    ↓
Return error response (with proper HTTP status)
```

## Usage Examples

### Calculate Commissions for Transaction

```python
from apps.commissions import services

# In a view or task
try:
    result = services.calculate_commission(transaction_id=txn.id)

    if result['success']:
        print(f"Created {result['commissions_created']} commissions")
        print(f"Total amount: {result['total_amount']}")
    else:
        print(f"Error: {result['error']}")

except services.CommissionError as e:
    # Handle error
    logger.error(f"Commission calculation failed: {e}")
```

### Approve Commission

```python
try:
    commission = services.approve_commission(
        commission_id=commission.id,
        approved_by_user=request.user,
        notes="Approved after review"
    )

    print(f"Approved commission {commission.id}")

except services.CommissionValidationError as e:
    # Commission not in valid state for approval
    return Response({'error': str(e)}, status=400)

except services.CommissionError as e:
    # Lock acquisition failed or other error
    return Response({'error': str(e)}, status=500)
```

### Batch Approve Commissions

```python
result = services.approve_commissions_batch(
    commission_ids=[id1, id2, id3],
    approved_by_user=request.user,
    notes="Batch approval - monthly review"
)

print(f"Approved: {result['approved_count']}")
print(f"Failed: {result['failed_count']}")
print(f"Errors: {result['errors']}")
```

### Create Payment

```python
try:
    result = services.create_commission_payment(
        agent_id=agent.id,
        commission_ids=None,  # None = all approved
        payment_method='bank_transfer',
        min_payout_threshold=Decimal('50.00')
    )

    print(f"Payment created: {result['payment_number']}")
    print(f"Amount: {result['total_amount']} {result['currency']}")

except services.InsufficientCommissionError as e:
    # Below minimum threshold
    print(f"Cannot create payment: {e}")
```

### Recalculate Commissions

```python
from datetime import datetime, timedelta

# Recalculate last 30 days
end_date = datetime.now()
start_date = end_date - timedelta(days=30)

result = services.recalculate_agent_commissions(
    agent_id=agent.id,
    date_range=(start_date, end_date),
    force=False  # Only recalculate pending
)

print(f"Processed: {result['transactions_processed']}")
print(f"Deleted: {result['commissions_deleted']}")
print(f"Created: {result['commissions_created']}")
```

## Testing Recommendations

### 1. Unit Tests

Test individual service functions with mocked dependencies:

```python
from apps.commissions import services
from apps.commissions.models import Commission
from django.test import TestCase

class CommissionServiceTests(TestCase):
    def test_approve_commission_success(self):
        # Test successful approval
        pass

    def test_approve_commission_already_approved(self):
        # Test validation error for non-pending commission
        pass

    def test_approve_commission_concurrent(self):
        # Test race condition handling
        pass
```

### 2. Integration Tests

Test full flow with actual database:

```python
def test_concurrent_commission_calculations(self):
    # Simulate concurrent requests
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = []
        for _ in range(5):
            future = executor.submit(
                services.calculate_commission,
                transaction_id=txn.id
            )
            futures.append(future)

        results = [f.result() for f in futures]

    # Verify only one succeeded, others got 'already_processed'
    success_count = sum(1 for r in results if r.get('commissions_created', 0) > 0)
    assert success_count == 1
```

### 3. Load Tests

Test under high concurrency:

```bash
# Using locust or similar tool
# Simulate 100 concurrent commission approval requests
locust -f tests/load_test_commissions.py --users 100 --spawn-rate 10
```

### 4. Edge Cases to Test

- [ ] Duplicate commission calculation attempts
- [ ] Concurrent approval of same commission
- [ ] Payment creation with insufficient balance
- [ ] Lock timeout scenarios
- [ ] Database constraint violations
- [ ] Transaction rollback on partial failures
- [ ] Cache failure scenarios (Redis down)
- [ ] Large batch operations (1000+ commissions)

## Performance Considerations

### 1. Index Optimization

Added indexes for common queries:
```python
# Fast lookup for duplicate detection
Index(fields=['transaction', 'agent', 'level', 'status'])

# Fast agent commission queries
Index(fields=['agent', 'status', 'created_at'])
```

### 2. Lock Timeout Settings

```python
# Adjust timeout based on operation
lock = cache.lock(lock_key, timeout=300)  # 5 minutes for calculation
lock = cache.lock(lock_key, timeout=60)   # 1 minute for approval
```

### 3. Batch Operations

Use bulk operations where possible:
```python
# Instead of individual saves in loop
Commission.objects.bulk_update(commissions, ['status', 'approved_at'])
```

### 4. Query Optimization

Always use `select_related()` and `prefetch_related()`:
```python
commissions = Commission.objects.filter(
    agent=agent
).select_related('transaction', 'agent', 'payment')
```

## Monitoring and Alerting

### Key Metrics to Monitor

1. **Commission Calculation Rate**
   - Successful calculations per minute
   - Failed calculations per minute
   - Average calculation time

2. **Lock Contention**
   - Lock acquisition failures
   - Lock wait times
   - Lock timeout rate

3. **Error Rates**
   - CommissionError exceptions
   - Database constraint violations
   - Transaction rollbacks

4. **Business Metrics**
   - Duplicate prevention rate
   - Average approval time
   - Payment processing time

### Logging

All operations are logged with structured data:

```python
logger.info(
    f"Created commission {commission.id} for agent {agent.agent_code} "
    f"(Level {level}): {amount} {currency}",
    extra={
        'commission_id': str(commission.id),
        'agent_id': str(agent.id),
        'transaction_id': str(transaction.id),
        'level': level,
        'amount': float(amount),
    }
)
```

## Migration Guide

### For Existing Code

1. **Replace direct model operations**:
   ```python
   # OLD
   commission.approve(user)

   # NEW
   services.approve_commission(commission.id, user)
   ```

2. **Wrap in try-except**:
   ```python
   try:
       services.approve_commission(commission.id, user)
   except services.CommissionError as e:
       # Handle error
   ```

3. **Update Celery tasks**:
   ```python
   # OLD
   Commission.objects.create(...)

   # NEW
   services.calculate_commission(transaction_id)
   ```

### Backward Compatibility

Model methods are kept but deprecated with warnings:
- `Commission.approve()` - logs warning
- `Commission.mark_paid()` - logs warning

This allows gradual migration without breaking existing code.

## Security Considerations

1. **Authorization**: Service functions don't check permissions - caller must verify
2. **Input Validation**: All inputs validated before processing
3. **SQL Injection**: Using Django ORM prevents SQL injection
4. **Audit Trail**: All operations logged with user information
5. **Data Integrity**: Database constraints prevent invalid states

## Conclusion

The services layer provides:
- ✅ Race condition protection
- ✅ Idempotency
- ✅ Proper error handling
- ✅ Transaction safety
- ✅ Comprehensive logging
- ✅ Input validation
- ✅ Scalability

All commission operations should now use the services layer instead of direct model operations.
