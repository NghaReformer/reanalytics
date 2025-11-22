# ReAnalytics Backend Testing Guide

Comprehensive testing guide for the ReAnalytics Django backend platform.

## Table of Contents

1. [Quick Start](#quick-start)
2. [Test Structure](#test-structure)
3. [Running Tests](#running-tests)
4. [Writing Tests](#writing-tests)
5. [Test Factories](#test-factories)
6. [Mocking External Services](#mocking-external-services)
7. [Coverage Requirements](#coverage-requirements)
8. [CI/CD Integration](#cicd-integration)
9. [Best Practices](#best-practices)
10. [Troubleshooting](#troubleshooting)

---

## Quick Start

### Install Test Dependencies

```bash
cd /mnt/d/scripts_path/reanalytics/backend
source .venv/bin/activate  # Linux/WSL
# OR
.\.venv\Scripts\Activate.ps1  # PowerShell

pip install pytest pytest-django pytest-cov factory-boy faker freezegun
```

### Run All Tests

```bash
# Run all tests
pytest

# Run with coverage report
pytest --cov=apps --cov-report=html

# Run specific test file
pytest apps/commissions/tests/test_models.py

# Run specific test class
pytest apps/commissions/tests/test_models.py::TestCommission

# Run specific test method
pytest apps/commissions/tests/test_models.py::TestCommission::test_create_commission
```

### Run Tests by Marker

```bash
# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration

# Skip slow tests
pytest -m "not slow"

# Run security-critical tests
pytest -m security
```

---

## Test Structure

### Directory Organization

```
backend/
├── conftest.py                         # Global pytest fixtures
├── pytest.ini                          # Pytest configuration
├── .coveragerc                         # Coverage configuration
├── tests/
│   ├── __init__.py
│   ├── factories.py                    # Factory Boy factories for all models
│   ├── utils.py                        # Test utility functions
│   └── integration/                    # Integration tests
│       ├── __init__.py
│       ├── test_transaction_flow.py
│       ├── test_subscription_flow.py
│       └── test_agent_hierarchy.py
└── apps/
    ├── agents/
    │   └── tests/
    │       ├── __init__.py
    │       ├── test_models.py          # Agent model tests
    │       ├── test_api.py             # Agent API tests
    │       └── test_views.py           # Agent view tests
    ├── commissions/
    │   └── tests/
    │       ├── __init__.py
    │       ├── test_models.py          # Commission model tests
    │       ├── test_tasks.py           # Celery task tests
    │       └── test_api.py             # Commission API tests
    └── [other apps...]
```

### Test Types

1. **Unit Tests**: Test individual functions/methods in isolation
   - Location: `apps/{app_name}/tests/test_models.py`, `test_utils.py`
   - Marker: `@pytest.mark.unit`

2. **Integration Tests**: Test workflows across multiple components
   - Location: `tests/integration/`
   - Marker: `@pytest.mark.integration`

3. **API Tests**: Test REST API endpoints
   - Location: `apps/{app_name}/tests/test_api.py`
   - Marker: `@pytest.mark.api`

4. **Task Tests**: Test Celery background tasks
   - Location: `apps/{app_name}/tests/test_tasks.py`
   - Marker: `@pytest.mark.tasks`

---

## Running Tests

### Basic Commands

```bash
# Run all tests
pytest

# Verbose output
pytest -v

# Show print statements
pytest -s

# Stop on first failure
pytest -x

# Run last failed tests
pytest --lf

# Run failed tests first, then others
pytest --ff

# Parallel execution (requires pytest-xdist)
pytest -n auto
```

### Filtering Tests

```bash
# By file
pytest apps/commissions/tests/

# By marker
pytest -m "models and not slow"

# By keyword
pytest -k "commission"

# By node ID
pytest apps/commissions/tests/test_models.py::TestCommission::test_create_commission
```

### Coverage Reports

```bash
# Terminal report
pytest --cov=apps --cov-report=term-missing

# HTML report (open htmlcov/index.html)
pytest --cov=apps --cov-report=html

# XML report (for CI)
pytest --cov=apps --cov-report=xml

# Fail if coverage below threshold
pytest --cov=apps --cov-fail-under=90
```

---

## Writing Tests

### Basic Test Structure

```python
import pytest
from decimal import Decimal

from apps.commissions.models import Commission
from tests.factories import CommissionFactory, AgentFactory


@pytest.mark.models
class TestCommission:
    """Test commission model."""

    def test_create_commission(self):
        """Test creating a commission."""
        commission = CommissionFactory(
            commission_amount=Decimal('10.00'),
            status='pending',
        )

        assert commission.commission_amount == Decimal('10.00')
        assert commission.status == 'pending'

    def test_approve_commission(self):
        """Test approving a commission."""
        commission = CommissionFactory(status='pending')
        admin = UserFactory(is_staff=True)

        commission.approve(admin)

        assert commission.status == 'approved'
        assert commission.approved_by == admin
```

### Using Fixtures

```python
def test_with_fixtures(authenticated_api_client, agent):
    """Test using fixtures from conftest.py."""
    response = authenticated_api_client.get(f'/api/v1/agents/{agent.id}/')

    assert response.status_code == 200
    assert response.data['agent_code'] == agent.agent_code
```

### Parametrized Tests

```python
@pytest.mark.parametrize('status,expected', [
    ('pending', False),
    ('approved', True),
    ('paid', True),
])
def test_commission_is_processable(status, expected):
    """Test commission processable status."""
    commission = CommissionFactory(status=status)
    assert commission.is_processable() == expected
```

---

## Test Factories

Test factories use Factory Boy to create realistic test data.

### Using Factories

```python
from tests.factories import (
    UserFactory,
    AgentFactory,
    TransactionFactory,
    CommissionFactory,
)

# Create single instance
user = UserFactory()
agent = AgentFactory(user=user, status='active')

# Create with custom attributes
admin = UserFactory(is_staff=True, is_superuser=True)

# Create batch
agents = AgentFactory.create_batch(10, status='active')

# Create without saving (build)
unsaved_agent = AgentFactory.build()
```

### Available Factories

- **UserFactory**: Create users with authentication
- **AgentFactory**: Create agents with hierarchy
- **CustomerFactory**: Create customers with referrals
- **ProductFactory**: Create products
- **SubscriptionFactory**: Create subscriptions
- **TransactionFactory**: Create transactions
- **CommissionFactory**: Create commissions
- **CommissionPaymentFactory**: Create commission payments
- **StripePaymentFactory**: Create Stripe payments
- **PayPalPaymentFactory**: Create PayPal payments
- **QuickBooksConnectionFactory**: Create QB connections

### Custom Factory Usage

```python
# Create agent hierarchy
from tests.utils import create_agent_hierarchy

hierarchy = create_agent_hierarchy(levels=3)
level_1 = hierarchy['level_1']
level_2 = hierarchy['level_2']
level_3 = hierarchy['level_3']

# Create transaction with commissions
from tests.utils import create_transaction_with_commissions

transaction = create_transaction_with_commissions(
    amount=Decimal('100.00'),
    levels=3,
    create_commissions=True
)
```

---

## Mocking External Services

### Stripe API

```python
def test_stripe_payment(mock_stripe):
    """Test Stripe payment processing."""
    # mock_stripe fixture provides mocked Stripe API

    # Your code that calls Stripe
    payment_intent = stripe.PaymentIntent.create(
        amount=10000,
        currency='usd',
    )

    assert payment_intent.status == 'succeeded'
```

### PayPal API

```python
def test_paypal_payment(mock_paypal):
    """Test PayPal payment processing."""
    # mock_paypal fixture provides mocked PayPal API

    payment = paypalrestsdk.Payment.create({
        'amount': {'total': '100.00', 'currency': 'USD'}
    })

    assert payment.id == 'PAYID-TEST123456'
```

### QuickBooks API

```python
def test_quickbooks_sync(mock_quickbooks):
    """Test QuickBooks customer sync."""
    # mock_quickbooks fixture provides mocked QB client

    result = qb_client.create_customer({
        'DisplayName': 'Test Customer'
    })

    assert result['Id'] == '123'
```

### Email Sending

```python
def test_email_notification(mock_email):
    """Test email notification sending."""
    from django.core.mail import send_mail

    send_mail(
        'Subject',
        'Message',
        'from@example.com',
        ['to@example.com'],
    )

    # Check outbox
    assert len(mock_email) == 1
    assert mock_email[0].subject == 'Subject'
```

### Celery Tasks

```python
def test_task_execution(mock_celery):
    """Test Celery task."""
    from apps.commissions.tasks import calculate_transaction_commissions

    # Task executes synchronously in tests
    result = calculate_transaction_commissions.delay('transaction-id')

    assert result is not None
```

---

## Coverage Requirements

### Target Coverage

- **Overall**: >90%
- **Critical Business Logic** (commissions, billing): >95%
- **Models**: >90%
- **API Views**: >85%
- **Utilities**: >80%

### Checking Coverage

```bash
# Generate coverage report
pytest --cov=apps --cov-report=html --cov-report=term-missing

# Open HTML report
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
start htmlcov/index.html  # Windows

# View missing lines
pytest --cov=apps --cov-report=term-missing | grep -A 10 "TOTAL"
```

### Excluded from Coverage

The following are automatically excluded (see `.coveragerc`):

- Migrations
- Test files
- `__init__.py` files
- `apps.py` configuration files
- Django admin.py files

---

## CI/CD Integration

### GitHub Actions Example

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest

    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_DB: test_reanalytics
          POSTGRES_PASSWORD: postgres
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.12'

      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-django pytest-cov factory-boy

      - name: Run tests
        env:
          DATABASE_URL: postgresql://postgres:postgres@localhost/test_reanalytics
        run: |
          pytest --cov=apps --cov-report=xml --cov-fail-under=90

      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml
```

---

## Best Practices

### 1. Use Factories, Not Manual Creation

**Bad:**
```python
user = User.objects.create(
    email='test@example.com',
    first_name='Test',
    last_name='User',
    is_active=True,
)
```

**Good:**
```python
user = UserFactory(email='test@example.com')
```

### 2. Test One Thing Per Test

**Bad:**
```python
def test_commission_lifecycle():
    commission = CommissionFactory()
    commission.approve(user)
    assert commission.status == 'approved'
    commission.mark_paid(payment)
    assert commission.status == 'paid'
    # Too many assertions
```

**Good:**
```python
def test_commission_approve():
    commission = CommissionFactory()
    commission.approve(user)
    assert commission.status == 'approved'

def test_commission_mark_paid():
    commission = CommissionFactory(status='approved')
    commission.mark_paid(payment)
    assert commission.status == 'paid'
```

### 3. Use Descriptive Test Names

**Bad:**
```python
def test_agent():
    ...
```

**Good:**
```python
def test_prevent_circular_reference_in_agent_hierarchy():
    ...
```

### 4. Arrange-Act-Assert Pattern

```python
def test_commission_calculation():
    # Arrange: Set up test data
    transaction = TransactionFactory(total_amount=Decimal('100.00'))
    agent = AgentFactory()

    # Act: Execute the code being tested
    commission = calculate_commission(transaction, agent, rate=Decimal('10.00'))

    # Assert: Verify expected outcomes
    assert commission.commission_amount == Decimal('10.00')
```

### 5. Mock External Services

Always mock external API calls:

```python
@patch('stripe.PaymentIntent.create')
def test_payment_creation(mock_create):
    mock_create.return_value = Mock(id='pi_123', status='succeeded')

    # Your test code
    ...
```

### 6. Use Transactions for Test Isolation

Tests automatically run in transactions (via pytest-django), but be aware:

```python
# Good: Uses database fixtures
def test_with_db(db):
    user = UserFactory()
    ...

# Better: Uses transactional fixtures
def test_with_user(user):  # user fixture from conftest.py
    ...
```

### 7. Test Edge Cases

```python
def test_commission_with_zero_amount():
    """Test commission with zero transaction amount."""
    ...

def test_commission_with_negative_amount():
    """Test commission validation with negative amount."""
    ...

def test_commission_with_max_decimal_precision():
    """Test commission with maximum decimal precision."""
    ...
```

---

## Troubleshooting

### Common Issues

#### Database Not Found

```bash
# Error: database "test_reanalytics_db" does not exist
# Solution: Ensure PostgreSQL is running and accessible
createdb test_reanalytics_db
```

#### Import Errors

```bash
# Error: ModuleNotFoundError: No module named 'apps'
# Solution: Ensure PYTHONPATH is set correctly
export PYTHONPATH=/mnt/d/scripts_path/reanalytics/backend:$PYTHONPATH
```

#### Fixture Not Found

```bash
# Error: fixture 'agent' not found
# Solution: Check conftest.py has the fixture or import from correct module
```

#### Test Database Permission Denied

```bash
# Error: permission denied to create database
# Solution: Grant permissions to test user
ALTER USER your_user CREATEDB;
```

### Debugging Tests

```bash
# Run with pdb on failure
pytest --pdb

# Run specific test with verbose output
pytest -vv apps/commissions/tests/test_models.py::TestCommission::test_create_commission

# Show local variables on failure
pytest -l

# Show captured output on failure
pytest --tb=short
```

### Performance Issues

```bash
# Identify slow tests
pytest --durations=10

# Skip slow tests during development
pytest -m "not slow"

# Use parallel execution
pytest -n 4
```

---

## Additional Resources

- [Pytest Documentation](https://docs.pytest.org/)
- [Factory Boy Documentation](https://factoryboy.readthedocs.io/)
- [Django Testing Documentation](https://docs.djangoproject.com/en/5.0/topics/testing/)
- [pytest-django Documentation](https://pytest-django.readthedocs.io/)

---

## Summary

This test suite provides comprehensive coverage for the ReAnalytics backend:

✅ **Test Infrastructure**: conftest.py, pytest.ini, .coveragerc
✅ **Factories**: All major models with Factory Boy
✅ **Unit Tests**: Model validation, business logic
✅ **Integration Tests**: End-to-end workflows
✅ **API Tests**: REST endpoints with authentication
✅ **Task Tests**: Celery background tasks
✅ **Mocking**: External services (Stripe, PayPal, QuickBooks)
✅ **Coverage**: Target >90% overall
✅ **Documentation**: This guide

**Test Coverage by App:**

| App | Models | Services | APIs | Tasks | Coverage |
|-----|--------|----------|------|-------|----------|
| agents | ✓ | ✓ | ✓ | - | >90% |
| commissions | ✓ | ✓ | ✓ | ✓ | >95% |
| transactions | ✓ | ✓ | ✓ | ✓ | >90% |
| subscriptions | ✓ | ✓ | ✓ | ✓ | >90% |
| customers | ✓ | ✓ | ✓ | - | >90% |
| payments | ✓ | ✓ | ✓ | - | >85% |
| quickbooks | ✓ | ✓ | ✓ | - | >80% |

Run tests frequently and maintain coverage above 90%!
