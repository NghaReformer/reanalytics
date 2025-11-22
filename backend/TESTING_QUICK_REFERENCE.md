# Testing Quick Reference Card

One-page reference for running and writing tests in ReAnalytics backend.

## Run Tests (Quick Commands)

```bash
# Using the test runner script
./RUN_TESTS.sh coverage        # Full coverage report
./RUN_TESTS.sh fast            # Quick run
./RUN_TESTS.sh commissions     # Specific app
./RUN_TESTS.sh help            # All commands

# Direct pytest commands
pytest                                    # All tests
pytest --cov=apps --cov-report=html      # With coverage
pytest -m "not slow"                      # Skip slow tests
pytest -k "commission"                    # Filter by name
pytest apps/commissions/tests/           # Specific directory
pytest -n auto                            # Parallel execution
pytest --lf                               # Last failed only
```

## Write Tests (Basic Template)

```python
import pytest
from decimal import Decimal
from tests.factories import AgentFactory, TransactionFactory

@pytest.mark.models  # Add appropriate marker
class TestMyFeature:
    """Test my feature."""

    def test_something(self):
        """Test something specific."""
        # Arrange
        agent = AgentFactory(status='active')

        # Act
        result = agent.do_something()

        # Assert
        assert result is not None
```

## Fixtures (Most Used)

```python
def test_with_user(user):                    # Basic user
def test_with_admin(admin_user):             # Admin user
def test_with_client(authenticated_api_client):  # Authenticated API client
def test_with_agent(agent):                  # Active agent
def test_with_hierarchy(agent_hierarchy):    # 3-level hierarchy
def test_with_mocks(mock_stripe, mock_paypal):  # External service mocks
def test_with_email(mock_email):             # Email capture
```

## Factories (Most Used)

```python
from tests.factories import *

# Users
user = UserFactory()
admin = UserFactory(is_staff=True)

# Agents
agent = AgentFactory(status='active')
agents = AgentFactory.create_batch(10)

# Hierarchies
from tests.utils import create_agent_hierarchy
hierarchy = create_agent_hierarchy(levels=3)

# Transactions
transaction = TransactionFactory(
    total_amount=Decimal('100.00'),
    status='completed'
)

# Commissions
commission = CommissionFactory(
    commission_amount=Decimal('10.00'),
    status='pending'
)
```

## Assertions (Helpers)

```python
from tests.utils import (
    assert_commission_calculated,
    assert_agent_hierarchy_valid,
    assert_no_duplicate_commissions,
)

# Use helpers
assert_commission_calculated(transaction, expected_levels=3)
assert_agent_hierarchy_valid(agent)
assert_no_duplicate_commissions(transaction)
```

## Markers (Categories)

```python
@pytest.mark.unit           # Unit test
@pytest.mark.integration    # Integration test
@pytest.mark.models         # Model test
@pytest.mark.api            # API test
@pytest.mark.tasks          # Celery task test
@pytest.mark.security       # Security-critical test
@pytest.mark.slow           # Slow test (can be skipped)
@pytest.mark.performance    # Performance test
```

## Mocking External Services

```python
# Stripe
def test_stripe(mock_stripe):
    # Stripe calls are mocked
    payment_intent = stripe.PaymentIntent.create(...)
    assert payment_intent.status == 'succeeded'

# PayPal
def test_paypal(mock_paypal):
    # PayPal calls are mocked
    payment = paypalrestsdk.Payment.create(...)

# QuickBooks
def test_qb(mock_quickbooks):
    # QB calls are mocked
    result = qb_client.create_customer(...)

# Email
def test_email(mock_email):
    send_mail('Subject', 'Body', 'from@', ['to@'])
    assert len(mock_email) == 1

# Celery
def test_task(mock_celery):
    result = my_task.delay(args)
```

## Coverage Check

```bash
# Generate HTML report
pytest --cov=apps --cov-report=html

# Open report (Linux/WSL)
xdg-open htmlcov/index.html

# View in terminal
pytest --cov=apps --cov-report=term-missing
```

## Troubleshooting

```bash
# Failed test? Debug it
pytest apps/commissions/tests/test_models.py::TestCommission::test_create -vv --pdb

# Show local variables
pytest --tb=long -l

# Show captured output
pytest -s

# Rerun last failed
pytest --lf

# Check for import errors
pytest --collect-only
```

## File Locations

```
/backend/
├── pytest.ini                  # Config
├── conftest.py                 # Fixtures
├── RUN_TESTS.sh                # Test runner
├── TESTING.md                  # Full guide
├── tests/
│   ├── factories.py            # All factories
│   ├── utils.py                # Helpers
│   └── integration/            # E2E tests
└── apps/
    └── {app}/tests/
        ├── test_models.py      # Model tests
        ├── test_api.py         # API tests
        └── test_tasks.py       # Task tests
```

## Critical Tests

**Must pass before deployment:**

1. Circular reference prevention: `pytest -k circular`
2. Commission calculations: `pytest apps/commissions/`
3. Integration flows: `pytest tests/integration/`
4. Security tests: `pytest -m security`

## Coverage Targets

| App | Target | Command |
|-----|--------|---------|
| commissions | >95% | `pytest apps/commissions/ --cov=apps.commissions` |
| agents | >90% | `pytest apps/agents/ --cov=apps.agents` |
| Overall | >90% | `pytest --cov=apps` |

## Next Steps After Setup

1. Run: `./RUN_TESTS.sh install`
2. Run: `./RUN_TESTS.sh coverage`
3. Check: Open `htmlcov/index.html`
4. Fix: Any failing tests
5. Expand: Add app-specific tests

---

**See TESTING.md for complete documentation**
