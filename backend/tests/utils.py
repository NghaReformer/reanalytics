"""
Test utility functions and helpers.

Provides reusable functions for common test operations like:
- Creating multi-level agent hierarchies
- Creating transactions with commissions
- Mocking external services
- Assertion helpers
"""

from decimal import Decimal
from typing import Dict, List, Optional
from unittest.mock import Mock, patch
from contextlib import contextmanager

from django.utils import timezone
from django.db import transaction as db_transaction

from tests.factories import (
    AgentFactory,
    AgentRelationshipFactory,
    CustomerFactory,
    ProductFactory,
    TransactionFactory,
    CommissionFactory,
    CommissionConfigGlobalFactory,
)


# ============================================================================
# AGENT HIERARCHY HELPERS
# ============================================================================

def create_agent_hierarchy(levels: int = 3, status: str = 'active') -> Dict[str, 'Agent']:
    """
    Create a multi-level agent hierarchy.

    Args:
        levels: Number of levels to create (default: 3)
        status: Status for all agents (default: 'active')

    Returns:
        Dict with keys 'level_1', 'level_2', etc., containing Agent instances

    Example:
        hierarchy = create_agent_hierarchy(levels=3)
        level_1 = hierarchy['level_1']  # Top-level agent
        level_2 = hierarchy['level_2']  # Direct child of level_1
        level_3 = hierarchy['level_3']  # Direct child of level_2
    """
    agents = {}
    parent = None

    for level in range(1, levels + 1):
        agent = AgentFactory(
            status=status,
            parent_agent=parent,
            tier_level=level,
        )
        agents[f'level_{level}'] = agent

        # Create relationship records for all ancestors
        if parent:
            current_parent = parent
            relationship_level = 1

            while current_parent:
                AgentRelationshipFactory(
                    agent=agent,
                    parent_agent=current_parent,
                    level=relationship_level,
                )
                current_parent = current_parent.parent_agent
                relationship_level += 1

        parent = agent

    return agents


def get_agent_upline(agent: 'Agent', max_levels: int = 10) -> List['Agent']:
    """
    Get all agents in the upline (parent hierarchy) of given agent.

    Args:
        agent: Agent to get upline for
        max_levels: Maximum levels to traverse (default: 10)

    Returns:
        List of Agent instances from immediate parent to top-level
    """
    upline = []
    current = agent.parent_agent
    level = 0

    while current and level < max_levels:
        upline.append(current)
        current = current.parent_agent
        level += 1

    return upline


def get_agent_downline(agent: 'Agent', max_levels: int = 10) -> List['Agent']:
    """
    Get all agents in the downline (child hierarchy) of given agent.

    Args:
        agent: Agent to get downline for
        max_levels: Maximum levels to traverse (default: 10)

    Returns:
        List of all descendant Agent instances
    """
    from apps.agents.models import Agent

    downline = []
    to_process = [agent]
    level = 0

    while to_process and level < max_levels:
        current = to_process.pop(0)
        children = Agent.objects.filter(parent_agent=current)

        for child in children:
            downline.append(child)
            to_process.append(child)

        level += 1

    return downline


# ============================================================================
# TRANSACTION & COMMISSION HELPERS
# ============================================================================

def create_transaction_with_commissions(
    agent: Optional['Agent'] = None,
    amount: Decimal = Decimal('100.00'),
    levels: int = 3,
    create_commissions: bool = True,
) -> 'Transaction':
    """
    Create a transaction with optional commission generation.

    Args:
        agent: Referring agent (will create hierarchy if None)
        amount: Transaction amount (default: 100.00)
        levels: Number of commission levels (default: 3)
        create_commissions: Whether to create commission records (default: True)

    Returns:
        Transaction instance with commissions created
    """
    # Create agent hierarchy if not provided
    if agent is None:
        hierarchy = create_agent_hierarchy(levels=levels)
        agent = hierarchy[f'level_{levels}']  # Use lowest level agent

    # Create customer referred by agent
    customer = CustomerFactory(referred_by_agent=agent)

    # Build referral chain
    referral_chain = []
    current_agent = agent
    level = 1

    while current_agent and level <= levels:
        referral_chain.append({
            'agent_id': str(current_agent.id),
            'agent_code': current_agent.agent_code,
            'level': level,
        })
        current_agent = current_agent.parent_agent
        level += 1

    # Create product
    product = ProductFactory()

    # Create transaction
    transaction = TransactionFactory(
        customer=customer,
        product=product,
        referred_by_agent=agent,
        referral_chain=referral_chain,
        status='completed',
        total_amount=amount,
        net_amount=amount,
        commission_level_1_rate=Decimal('10.0000'),
        commission_level_2_rate=Decimal('5.0000'),
        commission_level_3_rate=Decimal('2.0000'),
    )

    # Create commission records if requested
    if create_commissions:
        for referral in referral_chain:
            level = referral['level']
            rate = getattr(transaction, f'commission_level_{level}_rate', Decimal('0'))

            if rate > 0:
                commission_amount = amount * (rate / Decimal('100'))

                from apps.agents.models import Agent
                agent_obj = Agent.objects.get(id=referral['agent_id'])

                CommissionFactory(
                    transaction=transaction,
                    agent=agent_obj,
                    level=level,
                    commission_rate=rate,
                    commission_amount=commission_amount,
                    status='pending',
                )

    return transaction


def create_global_commission_config(
    rates: Optional[Dict[int, Decimal]] = None
) -> List['CommissionConfigGlobal']:
    """
    Create global commission configuration.

    Args:
        rates: Dict mapping level to rate (e.g., {1: Decimal('10.00'), 2: Decimal('5.00')})
               If None, uses default rates

    Returns:
        List of CommissionConfigGlobal instances
    """
    if rates is None:
        rates = {
            1: Decimal('10.0000'),
            2: Decimal('5.0000'),
            3: Decimal('2.0000'),
        }

    configs = []
    for level, rate in rates.items():
        config = CommissionConfigGlobalFactory(
            level=level,
            commission_value=rate,
            is_current=True,
            effective_from=timezone.now(),
        )
        configs.append(config)

    return configs


# ============================================================================
# ASSERTION HELPERS
# ============================================================================

def assert_commission_calculated(
    transaction: 'Transaction',
    expected_levels: int,
    expected_status: str = 'pending'
) -> None:
    """
    Assert that commissions were calculated correctly for a transaction.

    Args:
        transaction: Transaction to check
        expected_levels: Number of commission levels expected
        expected_status: Expected commission status (default: 'pending')

    Raises:
        AssertionError: If commissions don't match expectations
    """
    from apps.commissions.models import Commission

    commissions = Commission.objects.filter(transaction=transaction)
    actual_count = commissions.count()

    assert actual_count == expected_levels, (
        f"Expected {expected_levels} commissions, got {actual_count}"
    )

    for commission in commissions:
        assert commission.status == expected_status, (
            f"Commission {commission.id} has status {commission.status}, "
            f"expected {expected_status}"
        )

        # Verify commission amount matches rate
        expected_amount = transaction.total_amount * (
            commission.commission_rate / Decimal('100')
        )
        assert commission.commission_amount == expected_amount, (
            f"Commission amount {commission.commission_amount} doesn't match "
            f"expected {expected_amount}"
        )


def assert_agent_hierarchy_valid(agent: 'Agent') -> None:
    """
    Assert that agent hierarchy is valid (no circular references).

    Args:
        agent: Agent to validate

    Raises:
        AssertionError: If circular reference detected
    """
    visited = set([agent.id])
    current = agent.parent_agent
    max_depth = 100

    depth = 0
    while current and depth < max_depth:
        assert current.id not in visited, (
            f"Circular reference detected: Agent {current.agent_code} "
            f"creates a cycle in hierarchy"
        )
        visited.add(current.id)
        current = current.parent_agent
        depth += 1

    assert depth < max_depth, (
        f"Agent hierarchy too deep (>{max_depth} levels), "
        "possible circular reference"
    )


def assert_no_duplicate_commissions(transaction: 'Transaction') -> None:
    """
    Assert that no duplicate commissions exist for a transaction.

    Args:
        transaction: Transaction to check

    Raises:
        AssertionError: If duplicate commissions found
    """
    from apps.commissions.models import Commission

    commissions = Commission.objects.filter(transaction=transaction)
    agent_level_pairs = set()

    for commission in commissions:
        pair = (commission.agent_id, commission.level)
        assert pair not in agent_level_pairs, (
            f"Duplicate commission found for agent {commission.agent.agent_code} "
            f"at level {commission.level}"
        )
        agent_level_pairs.add(pair)


# ============================================================================
# MOCKING CONTEXT MANAGERS
# ============================================================================

@contextmanager
def mock_stripe_api():
    """
    Context manager to mock Stripe API calls.

    Usage:
        with mock_stripe_api() as mock:
            # mock.payment_intent, mock.customer, etc. available
            response = stripe.PaymentIntent.create(...)
    """
    with patch('stripe.PaymentIntent') as mock_payment_intent, \
         patch('stripe.Customer') as mock_customer, \
         patch('stripe.Subscription') as mock_subscription:

        mock_payment_intent.create.return_value = Mock(
            id='pi_test_123456',
            amount=10000,
            currency='usd',
            status='succeeded',
        )

        mock_customer.create.return_value = Mock(
            id='cus_test_123456',
            email='test@example.com',
        )

        mock_subscription.create.return_value = Mock(
            id='sub_test_123456',
            status='active',
        )

        yield {
            'payment_intent': mock_payment_intent,
            'customer': mock_customer,
            'subscription': mock_subscription,
        }


@contextmanager
def mock_paypal_api():
    """
    Context manager to mock PayPal API calls.

    Usage:
        with mock_paypal_api() as mock:
            response = paypalrestsdk.Payment.create(...)
    """
    with patch('paypalrestsdk.Payment') as mock_payment:
        mock_instance = Mock()
        mock_instance.create.return_value = True
        mock_instance.id = 'PAYID-TEST123456'
        mock_payment.return_value = mock_instance

        yield {'payment': mock_payment}


@contextmanager
def mock_quickbooks_api():
    """
    Context manager to mock QuickBooks API calls.

    Usage:
        with mock_quickbooks_api() as mock:
            response = qb_client.create_customer(...)
    """
    with patch('apps.quickbooks.services.QuickBooksClient') as mock_client:
        mock_instance = Mock()
        mock_instance.get_bearer_token.return_value = {
            'access_token': 'test_access_token',
            'refresh_token': 'test_refresh_token',
            'expires_in': 3600,
        }

        mock_client.return_value = mock_instance
        yield mock_instance


@contextmanager
def mock_celery_tasks():
    """
    Context manager to mock Celery task execution.
    Tasks will execute synchronously during tests.

    Usage:
        with mock_celery_tasks():
            task.delay(args)  # Executes immediately
    """
    with patch('celery.app.task.Task.apply_async') as mock_apply:
        mock_apply.side_effect = lambda args=(), kwargs={}, **opts: None
        yield mock_apply


# ============================================================================
# DATA GENERATION HELPERS
# ============================================================================

def generate_referral_chain(agent: 'Agent', max_levels: int = 10) -> List[Dict]:
    """
    Generate referral chain data structure from agent hierarchy.

    Args:
        agent: Starting agent (lowest in hierarchy)
        max_levels: Maximum levels to traverse (default: 10)

    Returns:
        List of dicts with agent_id, agent_code, and level
    """
    chain = []
    current = agent
    level = 1

    while current and level <= max_levels:
        chain.append({
            'agent_id': str(current.id),
            'agent_code': current.agent_code,
            'level': level,
        })
        current = current.parent_agent
        level += 1

    return chain


def calculate_expected_commission(
    amount: Decimal,
    rate: Decimal
) -> Decimal:
    """
    Calculate expected commission amount.

    Args:
        amount: Base transaction amount
        rate: Commission rate (as percentage, e.g., 10.0000 for 10%)

    Returns:
        Commission amount
    """
    return amount * (rate / Decimal('100'))


# ============================================================================
# PERFORMANCE TESTING HELPERS
# ============================================================================

def measure_query_count(func):
    """
    Decorator to measure number of database queries.

    Usage:
        @measure_query_count
        def test_my_view():
            # Test code
    """
    from django.test.utils import CaptureQueriesContext
    from django.db import connection

    def wrapper(*args, **kwargs):
        with CaptureQueriesContext(connection) as queries:
            result = func(*args, **kwargs)
        print(f"{func.__name__} executed {len(queries)} queries")
        return result

    return wrapper


def bulk_create_test_data(
    model_factory,
    count: int = 100,
    **factory_kwargs
) -> List:
    """
    Efficiently create large batches of test data.

    Args:
        model_factory: Factory class to use
        count: Number of instances to create
        **factory_kwargs: Additional kwargs for factory

    Returns:
        List of created model instances
    """
    instances = []

    # Use build instead of create for performance
    for _ in range(count):
        instance = model_factory.build(**factory_kwargs)
        instances.append(instance)

    # Bulk create
    model = model_factory._meta.model
    with db_transaction.atomic():
        created = model.objects.bulk_create(instances)

    return created


# ============================================================================
# CLEANUP HELPERS
# ============================================================================

def cleanup_test_files():
    """Clean up any test files created during tests."""
    import os
    import glob

    test_file_patterns = [
        '/tmp/test_*.pdf',
        '/tmp/test_*.xlsx',
        '/tmp/test_*.csv',
    ]

    for pattern in test_file_patterns:
        for filepath in glob.glob(pattern):
            try:
                os.unlink(filepath)
            except OSError:
                pass


def reset_sequences():
    """Reset database sequences for auto-incrementing fields."""
    from django.db import connection

    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT setval(pg_get_serial_sequence('"' || table_name || '"', 'id'), 1, false)
            FROM information_schema.tables
            WHERE table_schema = 'public' AND table_name NOT LIKE '%_pkey'
        """)
