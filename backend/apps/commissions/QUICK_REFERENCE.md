# Commission Services - Quick Reference Guide

## Import

```python
from apps.commissions import services
from apps.commissions.services import (
    CommissionError,
    CommissionValidationError,
    CommissionAlreadyExistsError,
    InsufficientCommissionError
)
```

## Common Operations

### Calculate Commissions for Transaction

```python
try:
    result = services.calculate_commission(
        transaction_id=transaction.id,
        force_recalculation=False  # Set True to recalculate existing
    )

    if result['success']:
        print(f"Created {result['commissions_created']} commissions")
        # result['commissions'] contains list of commission details
    else:
        print(f"Error: {result['error']}")

except services.CommissionAlreadyExistsError:
    # Commissions already exist for this transaction
    pass

except services.CommissionValidationError as e:
    # Invalid data (transaction not completed, no referral chain, etc.)
    logger.warning(f"Validation error: {e}")

except services.CommissionError as e:
    # Lock acquisition failed or other error
    logger.error(f"Commission error: {e}")
```

### Approve Single Commission

```python
try:
    commission = services.approve_commission(
        commission_id=commission.id,
        approved_by_user=request.user,
        notes="Approved after verification"
    )

    # commission is the updated Commission object
    print(f"Approved: {commission.id}")

except services.CommissionValidationError as e:
    # Commission not in 'pending' status or transaction not completed
    return Response({'error': str(e)}, status=400)

except services.CommissionError as e:
    # Lock acquisition failed
    return Response({'error': str(e)}, status=500)
```

### Approve Multiple Commissions (Batch)

```python
commission_ids = ['uuid1', 'uuid2', 'uuid3']

result = services.approve_commissions_batch(
    commission_ids=commission_ids,
    approved_by_user=request.user,
    notes="Monthly batch approval"
)

# Result contains:
# - approved_count: number of successful approvals
# - failed_count: number of failures
# - approved_ids: list of successfully approved commission IDs
# - errors: list of error dictionaries with commission_id and error message

print(f"Approved: {result['approved_count']}")
print(f"Failed: {result['failed_count']}")

for error in result['errors']:
    print(f"Commission {error['commission_id']}: {error['error']}")
```

### Create Payment for Agent

```python
from decimal import Decimal

try:
    result = services.create_commission_payment(
        agent_id=agent.id,
        commission_ids=None,  # None = all approved commissions
        # OR: commission_ids=['id1', 'id2']  # Specific commissions
        payment_method='bank_transfer',
        min_payout_threshold=Decimal('50.00'),  # Minimum $50
        processed_by_user=request.user
    )

    if result['success']:
        payment_id = result['payment_id']
        payment_number = result['payment_number']
        total_amount = result['total_amount']
        print(f"Payment {payment_number}: ${total_amount}")

except services.InsufficientCommissionError as e:
    # Total commission below minimum threshold
    print(f"Cannot create payment: {e}")

except services.CommissionError as e:
    # No eligible commissions or other error
    print(f"Error: {e}")
```

### Complete Payment

```python
try:
    payment = services.complete_commission_payment(
        payment_id=payment.id,
        completed_by_user=request.user,
        gateway_transaction_id='stripe_ch_123456',  # Optional
        notes="Payment processed via Stripe"  # Optional
    )

    # payment is the updated CommissionPayment object
    # All associated commissions are now marked as 'paid'
    print(f"Completed: {payment.payment_number}")

except services.CommissionValidationError as e:
    # Payment already completed or cancelled
    return Response({'error': str(e)}, status=400)

except services.CommissionError as e:
    # Lock acquisition failed
    return Response({'error': str(e)}, status=500)
```

### Recalculate Agent Commissions

```python
from datetime import datetime, timedelta

# Recalculate for specific date range
end_date = datetime.now()
start_date = end_date - timedelta(days=30)

result = services.recalculate_agent_commissions(
    agent_id=agent.id,
    date_range=(start_date, end_date),  # Optional
    force=False  # True = recalculate approved commissions too
)

print(f"Transactions processed: {result['transactions_processed']}")
print(f"Commissions deleted: {result['commissions_deleted']}")
print(f"Commissions created: {result['commissions_created']}")

if result['errors']:
    print(f"Errors: {len(result['errors'])}")
    for error in result['errors']:
        print(f"  Transaction {error['transaction_id']}: {error['error']}")
```

### Get Agent Commission Balance

```python
balance = services.calculate_agent_commission_balance(agent_id=agent.id)

print(f"Total earned: ${balance['total_earned']}")
print(f"Total paid: ${balance['total_paid']}")
print(f"Pending approval: ${balance['total_pending']}")
print(f"Approved (not paid): ${balance['total_approved']}")
print(f"Current balance: ${balance['balance']}")
```

### Get Commission Statistics

```python
from datetime import datetime, timedelta

# Stats for specific agent and date range
stats = services.get_commission_statistics(
    agent_id=agent.id,  # Optional
    date_range=(start_date, end_date)  # Optional
)

print(f"Total commissions: {stats['total_commissions']}")
print(f"Total amount: ${stats['total_amount']}")

# By status
for status, data in stats['by_status'].items():
    print(f"{status}: {data['count']} commissions, ${data['amount']}")

# By level
for level, data in stats['by_level'].items():
    print(f"Level {level}: {data['count']} commissions, ${data['amount']}")
```

### Get Eligible Commissions for Payment

```python
from decimal import Decimal

# Get all approved commissions ready for payment
commissions = services.get_eligible_commissions_for_payment(
    agent_id=agent.id,
    min_amount=Decimal('10.00')  # Only commissions >= $10
)

print(f"Found {commissions.count()} eligible commissions")
total = sum(c.commission_amount for c in commissions)
print(f"Total: ${total}")
```

## Error Handling Pattern

```python
from apps.commissions import services

def approve_commission_view(request, commission_id):
    try:
        commission = services.approve_commission(
            commission_id=commission_id,
            approved_by_user=request.user,
            notes=request.data.get('notes', '')
        )

        return Response({
            'success': True,
            'commission': CommissionSerializer(commission).data
        }, status=200)

    except services.CommissionValidationError as e:
        # User error (bad request)
        return Response({
            'success': False,
            'error': str(e)
        }, status=400)

    except services.CommissionError as e:
        # System error (lock failed, etc.)
        logger.error(f"Commission error: {e}")
        return Response({
            'success': False,
            'error': 'An error occurred processing your request'
        }, status=500)

    except Exception as e:
        # Unexpected error
        logger.exception(f"Unexpected error: {e}")
        return Response({
            'success': False,
            'error': 'An unexpected error occurred'
        }, status=500)
```

## Celery Task Pattern

```python
from celery import shared_task
from apps.commissions import services
import logging

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3)
def calculate_commissions_task(self, transaction_id):
    try:
        result = services.calculate_commission(
            transaction_id=transaction_id
        )

        if result['success']:
            logger.info(f"Calculated commissions for {transaction_id}")
            return result
        else:
            logger.error(f"Failed to calculate: {result['error']}")
            return result

    except services.CommissionAlreadyExistsError:
        # Already processed - not an error
        return {'success': True, 'already_processed': True}

    except services.CommissionError as e:
        # Retry on lock failures
        if "lock" in str(e).lower() and self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=60)
        logger.error(f"Commission error: {e}")
        return {'success': False, 'error': str(e)}

    except Exception as e:
        # Retry on unexpected errors
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))
        logger.exception(f"Unexpected error: {e}")
        return {'success': False, 'error': str(e)}
```

## Validation Helpers

```python
from apps.commissions.services import (
    validate_commission_rate,
    validate_commission_amount
)
from decimal import Decimal

# Validate rate (0-100%)
try:
    validate_commission_rate(Decimal('15.5'))  # OK
    validate_commission_rate(Decimal('-5'))    # Raises CommissionValidationError
    validate_commission_rate(Decimal('150'))   # Raises CommissionValidationError
except services.CommissionValidationError as e:
    print(f"Invalid rate: {e}")

# Validate amount
try:
    validate_commission_amount(Decimal('100.00'))  # OK
    validate_commission_amount(Decimal('-10.00'))  # Raises CommissionValidationError
except services.CommissionValidationError as e:
    print(f"Invalid amount: {e}")
```

## Migration from Old Code

### Before (Deprecated)

```python
# OLD - Direct model call (NO LOCKING)
commission = Commission.objects.get(pk=commission_id)
commission.approve(request.user)

# OLD - Batch without transaction
for commission in commissions:
    commission.approve(request.user)

# OLD - Payment completion
payment.mark_completed(request.user)
```

### After (Services Layer)

```python
# NEW - Services with proper locking
commission = services.approve_commission(
    commission_id=commission_id,
    approved_by_user=request.user
)

# NEW - Batch with transaction
result = services.approve_commissions_batch(
    commission_ids=commission_ids,
    approved_by_user=request.user
)

# NEW - Payment completion
payment = services.complete_commission_payment(
    payment_id=payment_id,
    completed_by_user=request.user
)
```

## Testing Examples

```python
from django.test import TestCase
from apps.commissions import services
from apps.commissions.tests.factories import (
    CommissionFactory,
    TransactionFactory,
    AgentFactory
)

class CommissionServiceTests(TestCase):
    def test_approve_commission(self):
        commission = CommissionFactory(status='pending')
        user = UserFactory()

        result = services.approve_commission(
            commission_id=commission.id,
            approved_by_user=user
        )

        commission.refresh_from_db()
        self.assertEqual(commission.status, 'approved')
        self.assertEqual(commission.approved_by, user)

    def test_approve_already_approved(self):
        commission = CommissionFactory(status='approved')
        user = UserFactory()

        with self.assertRaises(services.CommissionValidationError):
            services.approve_commission(
                commission_id=commission.id,
                approved_by_user=user
            )

    def test_concurrent_calculations(self):
        import concurrent.futures

        transaction = TransactionFactory(status='completed')

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [
                executor.submit(services.calculate_commission, transaction.id)
                for _ in range(5)
            ]
            results = [f.result() for f in futures]

        # Only one should create commissions
        success_count = sum(1 for r in results if r.get('commissions_created', 0) > 0)
        self.assertEqual(success_count, 1)
```

## Performance Tips

1. **Use batch operations** when approving multiple commissions:
   ```python
   # GOOD - Single transaction
   services.approve_commissions_batch(commission_ids, user)

   # BAD - Multiple transactions
   for commission_id in commission_ids:
       services.approve_commission(commission_id, user)
   ```

2. **Check balance before creating payment** to avoid unnecessary processing:
   ```python
   balance = services.calculate_agent_commission_balance(agent.id)
   if balance['total_approved'] >= Decimal('50.00'):
       services.create_commission_payment(agent.id, ...)
   ```

3. **Use select_related in views** when displaying commission data:
   ```python
   commissions = Commission.objects.select_related(
       'transaction', 'agent', 'payment'
   ).filter(agent=agent)
   ```

4. **Cache balance calculations** for dashboards:
   ```python
   from django.core.cache import cache

   cache_key = f"agent_balance:{agent.id}"
   balance = cache.get(cache_key)

   if balance is None:
       balance = services.calculate_agent_commission_balance(agent.id)
       cache.set(cache_key, balance, 300)  # 5 minutes
   ```

## Common Pitfalls

❌ **Don't** call model methods directly:
```python
commission.approve(user)  # Deprecated, no locking
commission.mark_paid(payment)  # Deprecated, no locking
```

✅ **Do** use services layer:
```python
services.approve_commission(commission.id, user)
services.complete_commission_payment(payment.id, user)
```

❌ **Don't** create commissions manually:
```python
Commission.objects.create(...)  # Bypasses validation and locking
```

✅ **Do** use calculate_commission:
```python
services.calculate_commission(transaction.id)
```

❌ **Don't** update commission status directly:
```python
commission.status = 'approved'
commission.save()  # No validation, no locking
```

✅ **Do** use appropriate service function:
```python
services.approve_commission(commission.id, user)
```

## Monitoring

Log all commission operations:
```python
import logging
logger = logging.getLogger(__name__)

result = services.calculate_commission(transaction.id)

if result['success']:
    logger.info(
        f"Commissions calculated for transaction {transaction.id}",
        extra={
            'transaction_id': str(transaction.id),
            'commissions_created': result['commissions_created'],
            'total_amount': result['total_amount']
        }
    )
```

Track key metrics:
- Commission calculation success/failure rate
- Lock acquisition failures
- Average processing time
- Duplicate prevention rate (cache hits)

## Support

For questions or issues:
1. Check the comprehensive README.md
2. Review the implementation summary
3. Check existing test cases for examples
4. Contact the backend team

## Version

- **Version**: 1.0
- **Last Updated**: 2025-11-22
- **Python**: 3.10+
- **Django**: 4.2+
- **Database**: PostgreSQL 14+
- **Cache**: Redis 6+
