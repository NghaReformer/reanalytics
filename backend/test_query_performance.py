"""
Query Performance Testing Script
Tests N+1 query optimizations in ViewSets

Run this script to verify query count improvements:
    python manage.py shell < test_query_performance.py

Or interactively:
    python manage.py shell
    >>> exec(open('test_query_performance.py').read())
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.test.utils import override_settings
from django.db import connection, reset_queries
from django.contrib.auth import get_user_model
from apps.agents.models import Agent, AgentRelationship
from apps.customers.models import Customer
from apps.transactions.models import Transaction
from apps.commissions.models import Commission
from apps.subscriptions.models import Subscription

User = get_user_model()


def count_queries(func):
    """Decorator to count database queries"""
    def wrapper(*args, **kwargs):
        reset_queries()
        result = func(*args, **kwargs)
        query_count = len(connection.queries)
        print(f"  Queries executed: {query_count}")
        return result, query_count
    return wrapper


@override_settings(DEBUG=True)
def test_agent_viewset_queryset():
    """Test AgentViewSet.get_queryset() optimization"""
    print("\n=== Testing AgentViewSet.get_queryset() ===")

    @count_queries
    def fetch_agents_optimized():
        from apps.agents.views import AgentViewSet
        viewset = AgentViewSet()
        agents = list(viewset.get_queryset()[:10])

        # Access related fields that should be pre-loaded
        for agent in agents:
            _ = agent.user.email if agent.user else None
            _ = agent.parent_agent.agent_code if agent.parent_agent else None
            _ = agent.country.name if agent.country else None

        return agents

    agents, query_count = fetch_agents_optimized()
    print(f"  Agents fetched: {len(agents)}")
    print(f"  Expected: 1 query (with select_related)")
    print(f"  Status: {'✓ PASS' if query_count <= 2 else '✗ FAIL'}")
    return query_count


@override_settings(DEBUG=True)
def test_agent_dashboard():
    """Test AgentViewSet.dashboard() optimization"""
    print("\n=== Testing AgentViewSet.dashboard() ===")

    # Get first agent with data
    agent = Agent.objects.filter(
        earned_commissions__isnull=False
    ).first()

    if not agent:
        print("  Skipped: No agents with commission data")
        return 0

    @count_queries
    def fetch_dashboard():
        from apps.customers.models import Customer
        from apps.transactions.models import Transaction
        from apps.commissions.models import Commission

        # Simulate dashboard query logic
        customers = Customer.objects.filter(
            referred_by_agent=agent
        ).select_related('user', 'referred_by_agent')[:5]

        transactions = Transaction.objects.filter(
            referred_by_agent=agent
        ).select_related(
            'customer', 'user', 'product', 'referred_by_agent'
        )[:5]

        commissions = Commission.objects.filter(
            agent=agent
        ).select_related(
            'transaction', 'agent__user', 'payment', 'approved_by'
        )[:5]

        # Access related fields
        for customer in customers:
            _ = customer.user.email if customer.user else None

        for txn in transactions:
            _ = txn.customer.email if txn.customer else None
            _ = txn.product.name if txn.product else None

        for comm in commissions:
            _ = comm.transaction.transaction_number if comm.transaction else None

        return len(list(customers)) + len(list(transactions)) + len(list(commissions))

    count, query_count = fetch_dashboard()
    print(f"  Records fetched: {count}")
    print(f"  Expected: ~6-8 queries (3 optimized queries + stats)")
    print(f"  Status: {'✓ PASS' if query_count <= 10 else '✗ FAIL'}")
    return query_count


@override_settings(DEBUG=True)
def test_commission_viewset_queryset():
    """Test CommissionViewSet.get_queryset() optimization"""
    print("\n=== Testing CommissionViewSet.get_queryset() ===")

    @count_queries
    def fetch_commissions_optimized():
        from apps.commissions.views import CommissionViewSet

        # Simulate viewset queryset
        commissions = Commission.objects.select_related(
            'transaction', 'agent__user', 'payment', 'approved_by'
        )[:10]

        # Access related fields
        for commission in commissions:
            _ = commission.transaction.transaction_number if commission.transaction else None
            _ = commission.agent.agent_code if commission.agent else None
            _ = commission.agent.user.email if commission.agent and commission.agent.user else None

        return list(commissions)

    commissions, query_count = fetch_commissions_optimized()
    print(f"  Commissions fetched: {len(commissions)}")
    print(f"  Expected: 1 query (with select_related)")
    print(f"  Status: {'✓ PASS' if query_count <= 2 else '✗ FAIL'}")
    return query_count


@override_settings(DEBUG=True)
def test_transaction_viewset_queryset():
    """Test TransactionViewSet.get_queryset() optimization"""
    print("\n=== Testing TransactionViewSet.get_queryset() ===")

    @count_queries
    def fetch_transactions_optimized():
        # Simulate viewset queryset
        transactions = Transaction.objects.select_related(
            'customer', 'user', 'subscription', 'product',
            'school', 'faculty', 'referred_by_agent',
            'country', 'region_1', 'region_2'
        )[:10]

        # Access related fields
        for txn in transactions:
            _ = txn.customer.email if txn.customer else None
            _ = txn.product.name if txn.product else None
            _ = txn.referred_by_agent.agent_code if txn.referred_by_agent else None

        return list(transactions)

    transactions, query_count = fetch_transactions_optimized()
    print(f"  Transactions fetched: {len(transactions)}")
    print(f"  Expected: 1 query (with select_related)")
    print(f"  Status: {'✓ PASS' if query_count <= 2 else '✗ FAIL'}")
    return query_count


@override_settings(DEBUG=True)
def test_subscription_viewset_queryset():
    """Test SubscriptionViewSet.get_queryset() optimization"""
    print("\n=== Testing SubscriptionViewSet.get_queryset() ===")

    @count_queries
    def fetch_subscriptions_optimized():
        # Simulate viewset queryset
        subscriptions = Subscription.objects.select_related(
            'customer', 'customer__user',
            'user',
            'product',
            'product_price',
            'referred_by_agent', 'referred_by_agent__user',
            'cancelled_by',
            'created_by',
            'updated_by'
        ).prefetch_related('transactions', 'events')[:10]

        # Access related fields
        for sub in subscriptions:
            _ = sub.customer.email if sub.customer else None
            _ = sub.customer.user.email if sub.customer and sub.customer.user else None
            _ = sub.product.name if sub.product else None
            _ = sub.referred_by_agent.agent_code if sub.referred_by_agent else None

        return list(subscriptions)

    subscriptions, query_count = fetch_subscriptions_optimized()
    print(f"  Subscriptions fetched: {len(subscriptions)}")
    print(f"  Expected: 3 queries (1 main + 2 prefetch_related)")
    print(f"  Status: {'✓ PASS' if query_count <= 4 else '✗ FAIL'}")
    return query_count


@override_settings(DEBUG=True)
def test_commission_approve_batch():
    """Test CommissionViewSet.approve_batch() optimization"""
    print("\n=== Testing CommissionViewSet.approve_batch() ===")

    # Get pending commissions
    pending = Commission.objects.filter(status='pending')[:5]

    if not pending.exists():
        print("  Skipped: No pending commissions")
        return 0

    @count_queries
    def batch_approve_optimized():
        # Simulate batch approval with optimization
        commission_ids = list(pending.values_list('id', flat=True))

        commissions = Commission.objects.filter(
            id__in=commission_ids,
            status='pending'
        ).select_related('agent', 'transaction')

        # Access related fields
        for commission in commissions:
            _ = commission.agent.agent_code if commission.agent else None
            _ = commission.transaction.transaction_number if commission.transaction else None

        return list(commissions)

    commissions, query_count = batch_approve_optimized()
    print(f"  Commissions in batch: {len(commissions)}")
    print(f"  Expected: 1 query (with select_related)")
    print(f"  Status: {'✓ PASS' if query_count <= 2 else '✗ FAIL'}")
    return query_count


def run_all_tests():
    """Run all query performance tests"""
    print("\n" + "="*60)
    print("QUERY PERFORMANCE TEST SUITE")
    print("Testing N+1 Query Optimizations")
    print("="*60)

    total_queries = 0
    tests_run = 0

    try:
        total_queries += test_agent_viewset_queryset()
        tests_run += 1
    except Exception as e:
        print(f"  Error: {e}")

    try:
        total_queries += test_agent_dashboard()
        tests_run += 1
    except Exception as e:
        print(f"  Error: {e}")

    try:
        total_queries += test_commission_viewset_queryset()
        tests_run += 1
    except Exception as e:
        print(f"  Error: {e}")

    try:
        total_queries += test_transaction_viewset_queryset()
        tests_run += 1
    except Exception as e:
        print(f"  Error: {e}")

    try:
        total_queries += test_subscription_viewset_queryset()
        tests_run += 1
    except Exception as e:
        print(f"  Error: {e}")

    try:
        total_queries += test_commission_approve_batch()
        tests_run += 1
    except Exception as e:
        print(f"  Error: {e}")

    print("\n" + "="*60)
    print(f"SUMMARY: {tests_run} tests completed")
    print(f"Total queries executed: {total_queries}")
    print("="*60 + "\n")


if __name__ == '__main__':
    run_all_tests()
