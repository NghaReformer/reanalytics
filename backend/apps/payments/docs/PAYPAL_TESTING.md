# PayPal Integration Testing Guide

## Table of Contents
1. [Test Environment Setup](#test-environment-setup)
2. [Unit Tests](#unit-tests)
3. [Integration Tests](#integration-tests)
4. [End-to-End Tests](#end-to-end-tests)
5. [Webhook Testing](#webhook-testing)
6. [Load Testing](#load-testing)
7. [Test Data](#test-data)

## Test Environment Setup

### 1. Install Test Dependencies

```bash
# Ensure you're in the backend directory
cd /mnt/d/scripts_path/reanalytics/backend

# Install test dependencies (already in requirements.txt)
pip install pytest pytest-django pytest-cov factory-boy faker
```

### 2. Configure Test Settings

Create `config/settings/test.py`:

```python
from .base import *

# Use in-memory SQLite for faster tests
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
}

# Use console email backend for tests
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Disable Celery for synchronous testing
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# PayPal test configuration
PAYPAL_MODE = 'sandbox'
PAYPAL_CLIENT_ID = 'test_client_id'
PAYPAL_CLIENT_SECRET = 'test_client_secret'
PAYPAL_WEBHOOK_ID = 'WH-TEST123'
```

### 3. Configure pytest

Create `pytest.ini` in backend directory:

```ini
[pytest]
DJANGO_SETTINGS_MODULE = config.settings.test
python_files = tests.py test_*.py *_tests.py
python_classes = Test*
python_functions = test_*
addopts =
    --verbose
    --strict-markers
    --tb=short
    --cov=apps.payments
    --cov-report=html
    --cov-report=term-missing
markers =
    unit: Unit tests
    integration: Integration tests
    slow: Slow running tests
    paypal: PayPal-specific tests
```

## Unit Tests

### Test Models

Create `apps/payments/tests/test_paypal_models.py`:

```python
import pytest
from decimal import Decimal
from django.utils import timezone
from apps.payments.models import (
    PayPalAccount,
    PayPalPayment,
    PayPalSubscription,
    PayPalWebhookEvent,
    PayPalPayout
)


@pytest.mark.django_db
class TestPayPalAccount:
    """Test PayPalAccount model"""

    def test_create_paypal_account(self, user):
        """Test creating PayPal account"""
        account = PayPalAccount.objects.create(
            user=user,
            paypal_email='test@paypal.com',
            payer_id='PAYER123',
            verified=True
        )

        assert account.paypal_email == 'test@paypal.com'
        assert account.verified is True
        assert str(account) == f"{user.email} (test@paypal.com)"

    def test_paypal_account_constraint(self, user, customer):
        """Test that account must have either user or customer"""
        # Valid: has user
        account1 = PayPalAccount.objects.create(
            user=user,
            paypal_email='test1@paypal.com'
        )
        assert account1.user == user

        # Valid: has customer
        account2 = PayPalAccount.objects.create(
            customer=customer,
            paypal_email='test2@paypal.com'
        )
        assert account2.customer == customer

        # Invalid: has both (will be caught by constraint)
        with pytest.raises(Exception):
            PayPalAccount.objects.create(
                user=user,
                customer=customer,
                paypal_email='test3@paypal.com'
            )


@pytest.mark.django_db
class TestPayPalPayment:
    """Test PayPalPayment model"""

    def test_create_payment(self, paypal_account):
        """Test creating PayPal payment"""
        payment = PayPalPayment.objects.create(
            paypal_order_id='ORDER123',
            account=paypal_account,
            amount=Decimal('100.00'),
            currency='USD',
            status='created'
        )

        assert payment.amount == Decimal('100.00')
        assert payment.is_successful() is False

    def test_payment_is_successful(self, paypal_payment):
        """Test is_successful method"""
        paypal_payment.status = 'completed'
        paypal_payment.save()

        assert paypal_payment.is_successful() is True

    def test_payment_is_refundable(self, paypal_payment):
        """Test is_refundable method"""
        paypal_payment.status = 'completed'
        paypal_payment.amount = Decimal('100.00')
        paypal_payment.amount_refunded = Decimal('0.00')
        paypal_payment.save()

        assert paypal_payment.is_refundable() is True

        # After refund
        paypal_payment.amount_refunded = Decimal('100.00')
        paypal_payment.save()

        assert paypal_payment.is_refundable() is False

    def test_remaining_refundable_amount(self, paypal_payment):
        """Test remaining_refundable_amount method"""
        paypal_payment.status = 'completed'
        paypal_payment.amount = Decimal('100.00')
        paypal_payment.amount_refunded = Decimal('30.00')
        paypal_payment.save()

        assert paypal_payment.remaining_refundable_amount() == Decimal('70.00')


@pytest.mark.django_db
class TestPayPalSubscription:
    """Test PayPalSubscription model"""

    def test_create_subscription(self, subscription, paypal_account):
        """Test creating PayPal subscription"""
        paypal_sub = PayPalSubscription.objects.create(
            subscription=subscription,
            paypal_subscription_id='SUB123',
            paypal_plan_id='PLAN123',
            status='active'
        )

        assert paypal_sub.is_active() is True

    def test_days_until_renewal(self, paypal_subscription):
        """Test days_until_renewal calculation"""
        from datetime import timedelta

        paypal_subscription.next_billing_time = timezone.now() + timedelta(days=5)
        paypal_subscription.save()

        days = paypal_subscription.days_until_renewal()
        assert days == 5


@pytest.mark.django_db
class TestPayPalWebhookEvent:
    """Test PayPalWebhookEvent model"""

    def test_create_webhook_event(self):
        """Test creating webhook event"""
        event = PayPalWebhookEvent.objects.create(
            paypal_event_id='EVENT123',
            event_type='PAYMENT.CAPTURE.COMPLETED',
            data={'test': 'data'},
            paypal_created_at=timezone.now()
        )

        assert event.processed is False
        assert event.verified is False

    def test_mark_processed(self, paypal_webhook_event):
        """Test marking event as processed"""
        paypal_webhook_event.mark_processed()

        assert paypal_webhook_event.processed is True
        assert paypal_webhook_event.processed_at is not None

    def test_mark_failed(self, paypal_webhook_event):
        """Test marking event as failed"""
        paypal_webhook_event.mark_failed("Test error")

        assert paypal_webhook_event.error_message == "Test error"
        assert paypal_webhook_event.retry_count == 1


@pytest.mark.django_db
class TestPayPalPayout:
    """Test PayPalPayout model"""

    def test_create_payout(self, commission_payment):
        """Test creating PayPal payout"""
        payout = PayPalPayout.objects.create(
            commission_payment=commission_payment,
            paypal_payout_batch_id='BATCH123',
            paypal_payout_item_id='ITEM123',
            amount=Decimal('50.00'),
            currency='USD',
            status='pending',
            recipient_type='EMAIL',
            recipient_value='agent@example.com'
        )

        assert payout.is_completed() is False

    def test_payout_is_completed(self, paypal_payout):
        """Test is_completed method"""
        paypal_payout.status = 'success'
        paypal_payout.save()

        assert paypal_payout.is_completed() is True
```

### Test PayPal Service

Create `apps/payments/tests/test_paypal_service.py`:

```python
import pytest
from unittest.mock import Mock, patch, MagicMock
from decimal import Decimal
from apps.payments.services.paypal_service import PayPalService, PayPalServiceError


@pytest.mark.paypal
class TestPayPalService:
    """Test PayPal service methods"""

    def test_initialize_api(self):
        """Test PayPal SDK initialization"""
        service = PayPalService()
        assert PayPalService._api_initialized is True

    @patch('apps.payments.services.paypal_service.paypalrestsdk.Order')
    def test_create_order_success(self, mock_order):
        """Test creating PayPal order"""
        # Mock PayPal Order creation
        mock_order_instance = MagicMock()
        mock_order_instance.create.return_value = True
        mock_order_instance.id = 'ORDER123'
        mock_order_instance.status = 'CREATED'
        mock_order_instance.links = [
            MagicMock(rel='approve', href='https://paypal.com/approve')
        ]
        mock_order.return_value = mock_order_instance

        service = PayPalService()
        result = service.create_order(
            amount=Decimal('100.00'),
            currency='USD',
            description='Test payment'
        )

        assert result['order_id'] == 'ORDER123'
        assert result['status'] == 'CREATED'
        assert 'approval_url' in result

    @patch('apps.payments.services.paypal_service.paypalrestsdk.Order')
    def test_create_order_failure(self, mock_order):
        """Test order creation failure"""
        mock_order_instance = MagicMock()
        mock_order_instance.create.return_value = False
        mock_order_instance.error = {'message': 'Test error'}
        mock_order.return_value = mock_order_instance

        service = PayPalService()

        with pytest.raises(PayPalServiceError):
            service.create_order(amount=Decimal('100.00'))

    @patch('apps.payments.services.paypal_service.paypalrestsdk.Order')
    def test_capture_order_success(self, mock_order):
        """Test capturing PayPal order"""
        mock_order_instance = MagicMock()
        mock_order_instance.capture.return_value = True
        mock_order_instance.to_dict.return_value = {'id': 'ORDER123', 'status': 'COMPLETED'}
        mock_order.find.return_value = mock_order_instance

        service = PayPalService()
        result = service.capture_order('ORDER123')

        assert result['id'] == 'ORDER123'
        assert result['status'] == 'COMPLETED'

    @patch('apps.payments.services.paypal_service.requests')
    def test_create_billing_plan(self, mock_requests):
        """Test creating billing plan"""
        mock_response = Mock()
        mock_response.status_code = 201
        mock_response.json.return_value = {
            'id': 'PLAN123',
            'status': 'ACTIVE'
        }
        mock_requests.post.return_value = mock_response

        service = PayPalService()
        result = service.create_billing_plan(
            product_id='PROD123',
            name='Test Plan',
            description='Test Description',
            amount=Decimal('10.00'),
            currency='USD'
        )

        assert result['id'] == 'PLAN123'
        assert result['status'] == 'ACTIVE'

    @patch('apps.payments.services.paypal_service.paypalrestsdk.Payout')
    def test_create_payout_success(self, mock_payout):
        """Test creating payout"""
        mock_payout_instance = MagicMock()
        mock_payout_instance.create.return_value = True
        mock_payout_instance.batch_header.payout_batch_id = 'BATCH123'
        mock_payout_instance.batch_header.batch_status = 'PENDING'
        mock_payout.return_value = mock_payout_instance

        service = PayPalService()
        result = service.create_payout(
            recipient_email='agent@example.com',
            amount=Decimal('50.00'),
            currency='USD'
        )

        assert result['batch_id'] == 'BATCH123'
        assert result['batch_status'] == 'PENDING'
```

### Test Serializers

Create `apps/payments/tests/test_paypal_serializers.py`:

```python
import pytest
from decimal import Decimal
from apps.payments.serializers import (
    PayPalOrderCreateSerializer,
    PayPalRefundSerializer,
    PayPalBillingPlanCreateSerializer
)


class TestPayPalSerializers:
    """Test PayPal serializers"""

    def test_order_create_serializer_valid(self):
        """Test valid order creation data"""
        data = {
            'amount': '100.00',
            'currency': 'usd',
            'description': 'Test payment'
        }

        serializer = PayPalOrderCreateSerializer(data=data)
        assert serializer.is_valid()
        assert serializer.validated_data['currency'] == 'USD'

    def test_order_create_serializer_invalid_amount(self):
        """Test invalid amount (below minimum)"""
        data = {
            'amount': '0.25',  # Below $0.50 minimum
            'currency': 'USD'
        }

        serializer = PayPalOrderCreateSerializer(data=data)
        assert not serializer.is_valid()
        assert 'amount' in serializer.errors

    def test_refund_serializer_valid(self):
        """Test valid refund data"""
        data = {
            'capture_id': 'CAPTURE123',
            'amount': '50.00',
            'currency': 'USD',
            'note_to_payer': 'Refund for order'
        }

        serializer = PayPalRefundSerializer(data=data)
        assert serializer.is_valid()

    def test_billing_plan_serializer_valid(self):
        """Test valid billing plan data"""
        data = {
            'product_id': 'PROD123',
            'name': 'Monthly Plan',
            'description': 'Monthly subscription',
            'amount': '10.00',
            'currency': 'USD',
            'interval_unit': 'MONTH',
            'interval_count': 1
        }

        serializer = PayPalBillingPlanCreateSerializer(data=data)
        assert serializer.is_valid()
```

## Integration Tests

### Test Payment Flow

Create `apps/payments/tests/test_paypal_integration.py`:

```python
import pytest
from decimal import Decimal
from unittest.mock import patch, MagicMock
from django.urls import reverse
from rest_framework.test import APIClient
from apps.payments.models import PayPalAccount, PayPalPayment


@pytest.mark.django_db
@pytest.mark.integration
class TestPayPalPaymentFlow:
    """Test complete PayPal payment flow"""

    def setup_method(self):
        """Set up test client"""
        self.client = APIClient()

    @patch('apps.payments.services.paypal_service.paypalrestsdk.Order')
    def test_create_order_flow(self, mock_order, user):
        """Test creating order through API"""
        # Mock PayPal order creation
        mock_order_instance = MagicMock()
        mock_order_instance.create.return_value = True
        mock_order_instance.id = 'ORDER123'
        mock_order_instance.status = 'CREATED'
        mock_order_instance.links = [
            MagicMock(rel='approve', href='https://paypal.com/approve')
        ]
        mock_order.return_value = mock_order_instance

        # Authenticate
        self.client.force_authenticate(user=user)

        # Create order
        url = reverse('paypal-payment-create-order')
        data = {
            'amount': '100.00',
            'currency': 'USD',
            'description': 'Test payment'
        }

        response = self.client.post(url, data, format='json')

        assert response.status_code == 201
        assert 'order_id' in response.data
        assert 'approval_url' in response.data

        # Verify PayPalAccount created
        assert PayPalAccount.objects.filter(user=user).exists()

        # Verify PayPalPayment created
        assert PayPalPayment.objects.filter(paypal_order_id='ORDER123').exists()

    @patch('apps.payments.services.paypal_service.paypalrestsdk.Order')
    def test_capture_order_flow(self, mock_order, user, paypal_payment):
        """Test capturing order through API"""
        # Mock order capture
        mock_order_instance = MagicMock()
        mock_order_instance.capture.return_value = True
        mock_order_instance.to_dict.return_value = {
            'id': paypal_payment.paypal_order_id,
            'status': 'COMPLETED'
        }
        mock_order.find.return_value = mock_order_instance

        # Authenticate
        paypal_payment.account.user = user
        paypal_payment.account.save()
        self.client.force_authenticate(user=user)

        # Capture order
        url = reverse('paypal-payment-capture-order')
        data = {'order_id': paypal_payment.paypal_order_id}

        response = self.client.post(url, data, format='json')

        assert response.status_code == 200
        assert response.data['status'] == 'COMPLETED'

        # Verify payment updated
        paypal_payment.refresh_from_db()
        assert paypal_payment.status == 'completed'


@pytest.mark.django_db
@pytest.mark.integration
class TestPayPalWebhookFlow:
    """Test webhook processing flow"""

    def setup_method(self):
        """Set up test client"""
        self.client = APIClient()

    @patch('apps.payments.services.paypal_service.PayPalService.verify_webhook_signature')
    @patch('apps.payments.tasks.process_paypal_webhook.delay')
    def test_webhook_processing(self, mock_task, mock_verify, paypal_payment):
        """Test webhook event processing"""
        # Mock signature verification
        mock_verify.return_value = True

        # Create webhook payload
        webhook_data = {
            'id': 'EVENT123',
            'event_type': 'PAYMENT.CAPTURE.COMPLETED',
            'create_time': '2024-01-01T00:00:00Z',
            'resource': {
                'id': 'CAPTURE123',
                'amount': {
                    'value': '100.00',
                    'currency_code': 'USD'
                }
            }
        }

        # Send webhook
        url = reverse('paypal-webhook')
        response = self.client.post(
            url,
            webhook_data,
            format='json',
            HTTP_PAYPAL_TRANSMISSION_ID='TRANS123',
            HTTP_PAYPAL_TRANSMISSION_TIME='2024-01-01T00:00:00Z',
            HTTP_PAYPAL_CERT_URL='https://paypal.com/cert',
            HTTP_PAYPAL_TRANSMISSION_SIG='signature',
            HTTP_PAYPAL_AUTH_ALGO='SHA256withRSA'
        )

        assert response.status_code == 200

        # Verify task was scheduled
        mock_task.assert_called_once()
```

## End-to-End Tests

### Test Complete Payment Journey

Create `apps/payments/tests/test_paypal_e2e.py`:

```python
import pytest
from decimal import Decimal
from unittest.mock import patch, MagicMock
from apps.payments.models import PayPalPayment
from apps.payments.webhooks.paypal_webhooks import PayPalWebhookHandler


@pytest.mark.django_db
@pytest.mark.slow
class TestPayPalE2E:
    """End-to-end tests for PayPal integration"""

    @patch('apps.payments.services.paypal_service.paypalrestsdk')
    def test_complete_payment_journey(self, mock_paypal, user, transaction):
        """Test complete payment journey from creation to completion"""
        # 1. Create order
        mock_order = MagicMock()
        mock_order.create.return_value = True
        mock_order.id = 'ORDER123'
        mock_order.status = 'CREATED'
        mock_order.links = [MagicMock(rel='approve', href='http://approve')]
        mock_paypal.Order.return_value = mock_order

        from apps.payments.services.paypal_service import PayPalService
        service = PayPalService()

        order_result = service.create_order(
            amount=Decimal('100.00'),
            currency='USD'
        )

        assert order_result['order_id'] == 'ORDER123'

        # 2. Create payment record
        paypal_payment = PayPalPayment.objects.create(
            paypal_order_id='ORDER123',
            account=user.paypal_account,
            transaction=transaction,
            amount=Decimal('100.00'),
            currency='USD',
            status='created'
        )

        # 3. Simulate customer approval (webhook)
        approval_event = {
            'id': 'EVENT1',
            'event_type': 'CHECKOUT.ORDER.APPROVED',
            'create_time': '2024-01-01T00:00:00Z',
            'resource': {'id': 'ORDER123'}
        }

        PayPalWebhookHandler.handle_event(approval_event)

        paypal_payment.refresh_from_db()
        assert paypal_payment.status == 'approved'

        # 4. Capture order
        mock_order.capture.return_value = True
        mock_order.to_dict.return_value = {
            'id': 'ORDER123',
            'status': 'COMPLETED',
            'purchase_units': [{
                'payments': {
                    'captures': [{'id': 'CAPTURE123'}]
                }
            }]
        }
        mock_paypal.Order.find.return_value = mock_order

        capture_result = service.capture_order('ORDER123')

        assert capture_result['status'] == 'COMPLETED'

        # 5. Process capture webhook
        capture_event = {
            'id': 'EVENT2',
            'event_type': 'PAYMENT.CAPTURE.COMPLETED',
            'create_time': '2024-01-01T00:00:01Z',
            'resource': {
                'id': 'CAPTURE123',
                'amount': {'value': '100.00'},
                'seller_receivable_breakdown': {
                    'paypal_fee': {'value': '3.50'}
                }
            }
        }

        PayPalWebhookHandler.handle_event(capture_event)

        # 6. Verify final state
        paypal_payment.refresh_from_db()
        assert paypal_payment.status == 'completed'
        assert paypal_payment.paypal_capture_id == 'CAPTURE123'
        assert paypal_payment.paypal_fee == Decimal('3.50')

        transaction.refresh_from_db()
        assert transaction.status == 'completed'
```

## Webhook Testing

### Webhook Event Samples

Create test event files in `apps/payments/tests/fixtures/`:

**payment_capture_completed.json:**
```json
{
  "id": "WH-123",
  "event_version": "1.0",
  "create_time": "2024-01-01T00:00:00Z",
  "resource_type": "capture",
  "event_type": "PAYMENT.CAPTURE.COMPLETED",
  "summary": "Payment completed",
  "resource": {
    "id": "CAPTURE123",
    "amount": {
      "currency_code": "USD",
      "value": "100.00"
    },
    "seller_receivable_breakdown": {
      "gross_amount": {
        "currency_code": "USD",
        "value": "100.00"
      },
      "paypal_fee": {
        "currency_code": "USD",
        "value": "3.50"
      },
      "net_amount": {
        "currency_code": "USD",
        "value": "96.50"
      }
    },
    "status": "COMPLETED",
    "create_time": "2024-01-01T00:00:00Z"
  }
}
```

## Load Testing

### Using Locust

Create `apps/payments/tests/locustfile.py`:

```python
from locust import HttpUser, task, between
import json


class PayPalUser(HttpUser):
    """Load test PayPal endpoints"""

    wait_time = between(1, 3)

    def on_start(self):
        """Log in user"""
        response = self.client.post("/api/v1/auth/login/", json={
            "email": "test@example.com",
            "password": "testpass123"
        })
        self.token = response.json()['token']
        self.client.headers['Authorization'] = f'Bearer {self.token}'

    @task(3)
    def create_order(self):
        """Test order creation endpoint"""
        self.client.post("/api/v1/payments/paypal/payments/create_order/", json={
            "amount": "100.00",
            "currency": "USD",
            "description": "Load test payment"
        })

    @task(1)
    def list_payments(self):
        """Test list payments endpoint"""
        self.client.get("/api/v1/payments/paypal/payments/")
```

Run load tests:
```bash
locust -f apps/payments/tests/locustfile.py --host=http://localhost:8000
```

## Test Data

### Fixtures

Create `apps/payments/tests/conftest.py`:

```python
import pytest
from decimal import Decimal
from django.contrib.auth import get_user_model
from apps.payments.models import (
    PayPalAccount,
    PayPalPayment,
    PayPalSubscription,
    PayPalWebhookEvent,
    PayPalPayout
)

User = get_user_model()


@pytest.fixture
def user(db):
    """Create test user"""
    return User.objects.create_user(
        email='test@example.com',
        password='testpass123',
        first_name='Test',
        last_name='User'
    )


@pytest.fixture
def paypal_account(db, user):
    """Create PayPal account"""
    return PayPalAccount.objects.create(
        user=user,
        paypal_email='test@paypal.com',
        payer_id='PAYER123',
        verified=True
    )


@pytest.fixture
def paypal_payment(db, paypal_account):
    """Create PayPal payment"""
    return PayPalPayment.objects.create(
        paypal_order_id='ORDER123',
        account=paypal_account,
        amount=Decimal('100.00'),
        currency='USD',
        status='created'
    )


@pytest.fixture
def paypal_subscription(db, subscription):
    """Create PayPal subscription"""
    return PayPalSubscription.objects.create(
        subscription=subscription,
        paypal_subscription_id='SUB123',
        paypal_plan_id='PLAN123',
        status='active'
    )


@pytest.fixture
def paypal_webhook_event(db):
    """Create webhook event"""
    from django.utils import timezone
    return PayPalWebhookEvent.objects.create(
        paypal_event_id='EVENT123',
        event_type='PAYMENT.CAPTURE.COMPLETED',
        data={'test': 'data'},
        paypal_created_at=timezone.now()
    )


@pytest.fixture
def paypal_payout(db, commission_payment):
    """Create PayPal payout"""
    return PayPalPayout.objects.create(
        commission_payment=commission_payment,
        paypal_payout_batch_id='BATCH123',
        paypal_payout_item_id='ITEM123',
        amount=Decimal('50.00'),
        currency='USD',
        status='pending',
        recipient_type='EMAIL',
        recipient_value='agent@example.com'
    )
```

## Running Tests

### Run All Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=apps.payments --cov-report=html

# Run specific test file
pytest apps/payments/tests/test_paypal_models.py

# Run with specific marker
pytest -m paypal

# Run integration tests only
pytest -m integration

# Run with verbose output
pytest -v

# Stop on first failure
pytest -x
```

### Continuous Integration

Add to `.github/workflows/tests.yml`:

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
    - uses: actions/checkout@v2

    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: 3.12

    - name: Install dependencies
      run: |
        pip install -r requirements.txt

    - name: Run tests
      env:
        PAYPAL_MODE: sandbox
        PAYPAL_CLIENT_ID: test_id
        PAYPAL_CLIENT_SECRET: test_secret
      run: |
        pytest --cov=apps.payments --cov-report=xml

    - name: Upload coverage
      uses: codecov/codecov-action@v2
```

## Test Coverage Goals

Aim for:
- Overall coverage: > 90%
- Models: > 95%
- Services: > 85%
- Views: > 80%
- Webhooks: > 90%

## Next Steps

1. Write additional test cases for edge cases
2. Add performance tests
3. Set up continuous integration
4. Create test documentation
5. Add integration with external testing tools
6. Set up automated testing pipeline

## Resources

- [pytest Documentation](https://docs.pytest.org/)
- [Django Testing Guide](https://docs.djangoproject.com/en/stable/topics/testing/)
- [PayPal Testing Guide](https://developer.paypal.com/api/rest/sandbox/)
- [Locust Documentation](https://docs.locust.io/)
