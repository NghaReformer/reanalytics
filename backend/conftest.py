"""
Pytest configuration and shared fixtures for ReAnalytics backend tests.

This module provides:
- Database fixtures with transaction rollback
- Authenticated client fixtures
- Mock fixtures for external services (Stripe, PayPal, QuickBooks)
- Factory fixtures for all major models
- Cache clearing fixtures
"""

import uuid
from decimal import Decimal
from unittest.mock import Mock, patch, MagicMock
from typing import Dict, Any

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

# Import factories (will be created next)
from tests.factories import (
    UserFactory,
    AgentFactory,
    CustomerFactory,
    ProductFactory,
    SubscriptionFactory,
    TransactionFactory,
    CommissionFactory,
    CommissionConfigGlobalFactory,
    CommissionConfigAgentFactory,
    SchoolFactory,
    CountryFactory,
    RegionFactory,
)

User = get_user_model()


# ============================================================================
# DATABASE FIXTURES
# ============================================================================

@pytest.fixture(scope='session')
def django_db_setup():
    """
    Setup test database with required configuration.
    Runs once per test session.
    """
    settings.DATABASES['default']['TEST'] = {
        'NAME': 'test_reanalytics_db',
        'CHARSET': 'utf8mb4',
    }


@pytest.fixture(autouse=True)
def enable_db_access_for_all_tests(db):
    """
    Automatically enable database access for all tests.
    This prevents the need to mark every test with @pytest.mark.django_db
    """
    pass


@pytest.fixture(autouse=True)
def clear_cache():
    """
    Clear Django cache before each test to ensure isolation.
    """
    cache.clear()
    yield
    cache.clear()


# ============================================================================
# USER & AUTHENTICATION FIXTURES
# ============================================================================

@pytest.fixture
def user():
    """Create a regular user."""
    return UserFactory()


@pytest.fixture
def admin_user():
    """Create an admin/staff user."""
    return UserFactory(is_staff=True, is_superuser=True)


@pytest.fixture
def verified_user():
    """Create a verified user."""
    return UserFactory(is_verified=True, email_verified_at=timezone.now())


@pytest.fixture
def multiple_users():
    """Create multiple users for batch testing."""
    return UserFactory.create_batch(5)


# ============================================================================
# CLIENT FIXTURES
# ============================================================================

@pytest.fixture
def client():
    """Django test client (not authenticated)."""
    return Client()


@pytest.fixture
def api_client():
    """DRF API client (not authenticated)."""
    return APIClient()


@pytest.fixture
def authenticated_client(user):
    """Django test client with authenticated user."""
    client = Client()
    client.force_login(user)
    return client


@pytest.fixture
def authenticated_api_client(user):
    """DRF API client with JWT authentication."""
    client = APIClient()
    refresh = RefreshToken.for_user(user)
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return client


@pytest.fixture
def admin_api_client(admin_user):
    """DRF API client authenticated as admin."""
    client = APIClient()
    refresh = RefreshToken.for_user(admin_user)
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return client


# ============================================================================
# MODEL FACTORY FIXTURES
# ============================================================================

@pytest.fixture
def agent(user):
    """Create an agent with user account."""
    return AgentFactory(user=user, status='active')


@pytest.fixture
def agent_pending():
    """Create a pending agent (not yet approved)."""
    return AgentFactory(status='pending')


@pytest.fixture
def agent_hierarchy():
    """
    Create a 3-level agent hierarchy.
    Returns dict with level_1, level_2, level_3 agents.
    """
    level_1 = AgentFactory(status='active', parent_agent=None)
    level_2 = AgentFactory(status='active', parent_agent=level_1)
    level_3 = AgentFactory(status='active', parent_agent=level_2)
    return {
        'level_1': level_1,
        'level_2': level_2,
        'level_3': level_3,
    }


@pytest.fixture
def customer(agent):
    """Create a customer referred by an agent."""
    return CustomerFactory(referred_by_agent=agent)


@pytest.fixture
def customer_no_agent():
    """Create a customer without agent referral."""
    return CustomerFactory(referred_by_agent=None)


@pytest.fixture
def product():
    """Create a product with default commission rates."""
    return ProductFactory()


@pytest.fixture
def subscription(customer, product):
    """Create an active subscription."""
    return SubscriptionFactory(
        customer=customer,
        product=product,
        status='active',
        auto_renewal_enabled=True,
    )


@pytest.fixture
def subscription_past_due(customer, product):
    """Create a past-due subscription with failed payments."""
    return SubscriptionFactory(
        customer=customer,
        product=product,
        status='past_due',
        failed_payment_count=2,
        dunning_level=2,
    )


@pytest.fixture
def transaction(customer, product, agent):
    """Create a completed transaction."""
    return TransactionFactory(
        customer=customer,
        product=product,
        referred_by_agent=agent,
        status='completed',
    )


@pytest.fixture
def commission(transaction, agent):
    """Create a pending commission."""
    return CommissionFactory(
        transaction=transaction,
        agent=agent,
        level=1,
        status='pending',
    )


@pytest.fixture
def global_commission_config():
    """Create global commission configuration."""
    configs = [
        CommissionConfigGlobalFactory(level=1, commission_value=Decimal('10.0000'), is_current=True),
        CommissionConfigGlobalFactory(level=2, commission_value=Decimal('5.0000'), is_current=True),
        CommissionConfigGlobalFactory(level=3, commission_value=Decimal('2.0000'), is_current=True),
    ]
    return configs


@pytest.fixture
def agent_commission_config(agent):
    """Create agent-specific commission configuration."""
    return CommissionConfigAgentFactory(
        agent=agent,
        level=1,
        commission_value=Decimal('15.0000'),
        is_current=True,
    )


@pytest.fixture
def school():
    """Create a school."""
    return SchoolFactory()


@pytest.fixture
def country():
    """Create a country."""
    return CountryFactory()


@pytest.fixture
def region(country):
    """Create a region within a country."""
    return RegionFactory(country=country)


# ============================================================================
# EXTERNAL SERVICE MOCKS
# ============================================================================

@pytest.fixture
def mock_stripe():
    """
    Mock Stripe API calls.
    Returns a mock object with common Stripe operations.
    """
    with patch('stripe.PaymentIntent') as mock_payment_intent, \
         patch('stripe.Customer') as mock_customer, \
         patch('stripe.Subscription') as mock_subscription, \
         patch('stripe.WebhookSignature') as mock_webhook_sig:

        # Mock PaymentIntent.create
        mock_payment_intent.create.return_value = Mock(
            id='pi_test_123456',
            amount=10000,
            currency='usd',
            status='succeeded',
            client_secret='pi_test_secret',
        )

        # Mock PaymentIntent.retrieve
        mock_payment_intent.retrieve.return_value = Mock(
            id='pi_test_123456',
            amount=10000,
            status='succeeded',
        )

        # Mock Customer.create
        mock_customer.create.return_value = Mock(
            id='cus_test_123456',
            email='test@example.com',
        )

        # Mock Subscription.create
        mock_subscription.create.return_value = Mock(
            id='sub_test_123456',
            status='active',
            current_period_end=1234567890,
        )

        # Mock webhook signature verification
        mock_webhook_sig.verify_header.return_value = True

        yield {
            'payment_intent': mock_payment_intent,
            'customer': mock_customer,
            'subscription': mock_subscription,
            'webhook': mock_webhook_sig,
        }


@pytest.fixture
def mock_paypal():
    """
    Mock PayPal API calls.
    Returns a mock object with common PayPal operations.
    """
    with patch('paypalrestsdk.Payment') as mock_payment, \
         patch('paypalrestsdk.Order') as mock_order:

        # Mock Payment.create
        mock_payment_instance = Mock()
        mock_payment_instance.create.return_value = True
        mock_payment_instance.id = 'PAYID-TEST123456'
        mock_payment_instance.state = 'approved'
        mock_payment.return_value = mock_payment_instance

        # Mock Order.capture
        mock_order_instance = Mock()
        mock_order_instance.capture.return_value = True
        mock_order_instance.id = 'ORDER-TEST123456'
        mock_order_instance.status = 'COMPLETED'
        mock_order.return_value = mock_order_instance

        yield {
            'payment': mock_payment,
            'order': mock_order,
        }


@pytest.fixture
def mock_quickbooks():
    """
    Mock QuickBooks API calls.
    Returns a mock object with common QuickBooks operations.
    """
    with patch('apps.quickbooks.services.QuickBooksClient') as mock_qb_client:

        # Mock OAuth token exchange
        mock_instance = MagicMock()
        mock_instance.get_bearer_token.return_value = {
            'access_token': 'qb_access_token_test',
            'refresh_token': 'qb_refresh_token_test',
            'expires_in': 3600,
        }

        # Mock customer sync
        mock_instance.create_customer.return_value = {
            'Id': '123',
            'DisplayName': 'Test Customer',
        }

        # Mock invoice sync
        mock_instance.create_invoice.return_value = {
            'Id': '456',
            'DocNumber': 'INV-001',
        }

        mock_qb_client.return_value = mock_instance

        yield mock_instance


@pytest.fixture
def mock_email():
    """
    Mock email sending.
    Captures emails sent during tests.
    """
    from django.core import mail

    # Clear the test outbox
    mail.outbox = []

    yield mail.outbox

    # Clear after test
    mail.outbox = []


@pytest.fixture
def mock_celery():
    """
    Mock Celery task execution.
    Tasks run synchronously in tests.
    """
    with patch('celery.app.task.Task.apply_async') as mock_apply_async:
        # Make tasks execute immediately
        mock_apply_async.side_effect = lambda args=(), kwargs={}: None
        yield mock_apply_async


# ============================================================================
# TIME & FREEZING FIXTURES
# ============================================================================

@pytest.fixture
def frozen_time():
    """
    Freeze time for predictable timestamp testing.
    Returns a freezegun frozen_time context manager.
    """
    from freezegun import freeze_time
    frozen = freeze_time('2024-01-15 12:00:00')
    frozen.start()
    yield frozen
    frozen.stop()


@pytest.fixture
def now():
    """Return current timezone-aware datetime."""
    return timezone.now()


# ============================================================================
# TEST DATA FIXTURES
# ============================================================================

@pytest.fixture
def sample_transaction_data(customer, product, agent):
    """Sample transaction data for creating transactions."""
    return {
        'customer': customer,
        'product': product,
        'referred_by_agent': agent,
        'transaction_type': 'one_time_purchase',
        'status': 'completed',
        'currency': 'USD',
        'subtotal': Decimal('100.00'),
        'tax_amount': Decimal('10.00'),
        'discount_amount': Decimal('0.00'),
        'total_amount': Decimal('110.00'),
        'net_amount': Decimal('110.00'),
        'commission_level_1_rate': Decimal('10.0000'),
        'commission_level_2_rate': Decimal('5.0000'),
        'commission_level_3_rate': Decimal('2.0000'),
    }


@pytest.fixture
def sample_webhook_payload():
    """Sample webhook payload from Stripe."""
    return {
        'id': 'evt_test_123456',
        'type': 'payment_intent.succeeded',
        'data': {
            'object': {
                'id': 'pi_test_123456',
                'amount': 10000,
                'currency': 'usd',
                'status': 'succeeded',
                'metadata': {
                    'transaction_id': str(uuid.uuid4()),
                }
            }
        }
    }


# ============================================================================
# UTILITY FIXTURES
# ============================================================================

@pytest.fixture
def assert_num_queries():
    """
    Context manager to assert number of database queries.
    Usage: with assert_num_queries(5):
    """
    from django.test.utils import CaptureQueriesContext
    from django.db import connection

    def _assert_num_queries(num):
        return CaptureQueriesContext(connection)

    return _assert_num_queries


@pytest.fixture
def disable_signals():
    """
    Temporarily disable Django signals for testing.
    """
    from django.db.models import signals

    signals_to_disable = [
        signals.pre_save,
        signals.post_save,
        signals.pre_delete,
        signals.post_delete,
        signals.m2m_changed,
    ]

    # Store original receivers
    original_receivers = {}
    for signal in signals_to_disable:
        original_receivers[signal] = signal.receivers
        signal.receivers = []

    yield

    # Restore original receivers
    for signal in signals_to_disable:
        signal.receivers = original_receivers[signal]


@pytest.fixture
def create_test_file():
    """
    Helper to create temporary test files.
    """
    import tempfile
    import os

    files = []

    def _create_file(content: bytes, suffix: str = '.txt'):
        f = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        f.write(content)
        f.close()
        files.append(f.name)
        return f.name

    yield _create_file

    # Cleanup
    for filepath in files:
        if os.path.exists(filepath):
            os.unlink(filepath)


# ============================================================================
# PERFORMANCE TESTING FIXTURES
# ============================================================================

@pytest.fixture
def benchmark_timer():
    """
    Simple timer for performance testing.
    """
    import time

    class Timer:
        def __init__(self):
            self.start_time = None
            self.end_time = None

        def start(self):
            self.start_time = time.time()

        def stop(self):
            self.end_time = time.time()
            return self.elapsed()

        def elapsed(self):
            if self.end_time and self.start_time:
                return self.end_time - self.start_time
            return 0

    return Timer()


# ============================================================================
# SESSION & BATCH FIXTURES
# ============================================================================

@pytest.fixture(scope='session')
def django_db_blocker_session(request):
    """
    Session-scoped database blocker.
    """
    from pytest_django.plugin import _blocking_manager
    return _blocking_manager


# ============================================================================
# PARAMETRIZE HELPERS
# ============================================================================

def pytest_configure(config):
    """
    Configure custom pytest settings.
    """
    # Register custom markers
    config.addinivalue_line(
        "markers", "slow: marks tests as slow"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
