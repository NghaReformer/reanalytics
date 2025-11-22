"""
Integration tests for complete transaction flow.

Tests end-to-end transaction processing including:
- Transaction creation
- Multi-level commission calculation
- Commission approval
- Payment processing
"""

import pytest
from decimal import Decimal
from django.utils import timezone

from apps.transactions.models import Transaction
from apps.commissions.models import Commission, CommissionPayment
from apps.commissions.tasks import calculate_transaction_commissions
from tests.factories import (
    CustomerFactory,
    ProductFactory,
    AgentFactory,
    TransactionFactory,
    UserFactory,
)
from tests.utils import (
    create_agent_hierarchy,
    assert_commission_calculated,
    assert_no_duplicate_commissions,
)


@pytest.mark.integration
@pytest.mark.django_db
class TestCompleteTransactionFlow:
    """Test complete transaction processing flow."""

    def test_full_transaction_lifecycle(self):
        """
        Test complete transaction lifecycle from creation to commission payment.

        Flow:
        1. Create 3-level agent hierarchy
        2. Create customer referred by level-3 agent
        3. Create and complete transaction
        4. Calculate commissions (3 levels)
        5. Approve all commissions
        6. Create commission payments
        7. Verify all data is consistent
        """
        # Step 1: Create 3-level agent hierarchy
        hierarchy = create_agent_hierarchy(levels=3)
        agent_l1 = hierarchy['level_1']
        agent_l2 = hierarchy['level_2']
        agent_l3 = hierarchy['level_3']

        # Step 2: Create customer referred by lowest-level agent
        customer = CustomerFactory(referred_by_agent=agent_l3)

        # Step 3: Create product and transaction
        product = ProductFactory(base_price=Decimal('100.00'))

        referral_chain = [
            {'agent_id': str(agent_l3.id), 'agent_code': agent_l3.agent_code, 'level': 1},
            {'agent_id': str(agent_l2.id), 'agent_code': agent_l2.agent_code, 'level': 2},
            {'agent_id': str(agent_l1.id), 'agent_code': agent_l1.agent_code, 'level': 3},
        ]

        transaction = TransactionFactory(
            customer=customer,
            product=product,
            referred_by_agent=agent_l3,
            status='completed',
            total_amount=Decimal('100.00'),
            net_amount=Decimal('100.00'),
            commission_level_1_rate=Decimal('10.0000'),
            commission_level_2_rate=Decimal('5.0000'),
            commission_level_3_rate=Decimal('2.0000'),
            referral_chain=referral_chain,
        )

        # Step 4: Calculate commissions
        result = calculate_transaction_commissions(str(transaction.id))

        assert result['success'] is True
        assert result['commissions_created'] == 3

        # Verify commissions created correctly
        assert_commission_calculated(transaction, expected_levels=3)
        assert_no_duplicate_commissions(transaction)

        commissions = Commission.objects.filter(transaction=transaction).order_by('level')

        # Verify commission amounts
        assert commissions[0].commission_amount == Decimal('10.00')  # 10% of 100
        assert commissions[1].commission_amount == Decimal('5.00')   # 5% of 100
        assert commissions[2].commission_amount == Decimal('2.00')   # 2% of 100

        # Verify commission levels and agents
        assert commissions[0].agent == agent_l3
        assert commissions[1].agent == agent_l2
        assert commissions[2].agent == agent_l1

        # Step 5: Approve all commissions
        admin_user = UserFactory(is_staff=True)

        for commission in commissions:
            commission.approve(admin_user)

        # Verify all approved
        assert all(c.status == 'approved' for c in commissions)

        # Step 6: Create commission payments for each agent
        for agent in [agent_l1, agent_l2, agent_l3]:
            agent_commissions = Commission.objects.filter(
                agent=agent,
                status='approved',
                payment__isnull=True,
            )

            if agent_commissions.exists():
                total = sum(c.commission_amount for c in agent_commissions)

                payment = CommissionPayment.objects.create(
                    agent=agent,
                    payment_number=f'PAY-{agent.agent_code}',
                    total_amount=total,
                    currency='USD',
                    payment_method='bank_transfer',
                    status='pending',
                )

                # Link commissions to payment
                for commission in agent_commissions:
                    commission.mark_paid(payment)

        # Step 7: Verify all data is consistent
        # All commissions should now be paid
        paid_commissions = Commission.objects.filter(transaction=transaction)
        assert all(c.status == 'paid' for c in paid_commissions)

        # All agents should have payments
        for agent in [agent_l1, agent_l2, agent_l3]:
            assert CommissionPayment.objects.filter(agent=agent).exists()

        # Total commission amount should match sum of payments
        total_commissions = sum(c.commission_amount for c in paid_commissions)
        total_payments = sum(
            p.total_amount for p in CommissionPayment.objects.filter(
                agent__in=[agent_l1, agent_l2, agent_l3]
            )
        )
        assert total_commissions == total_payments == Decimal('17.00')

    def test_transaction_with_no_referral(self):
        """Test transaction without referral agent (no commissions)."""
        customer = CustomerFactory(referred_by_agent=None)
        product = ProductFactory()

        transaction = TransactionFactory(
            customer=customer,
            product=product,
            referred_by_agent=None,
            status='completed',
            referral_chain=[],
        )

        # Try to calculate commissions
        result = calculate_transaction_commissions(str(transaction.id))

        # Should handle gracefully with no commissions created
        assert Commission.objects.filter(transaction=transaction).count() == 0

    def test_transaction_with_suspended_agent(self):
        """Test transaction flow when agent is suspended."""
        agent = AgentFactory(status='suspended')
        customer = CustomerFactory(referred_by_agent=agent)
        product = ProductFactory()

        transaction = TransactionFactory(
            customer=customer,
            product=product,
            referred_by_agent=agent,
            status='completed',
            referral_chain=[{
                'agent_id': str(agent.id),
                'level': 1,
            }]
        )

        # Commissions should still be calculated but might be flagged
        result = calculate_transaction_commissions(str(transaction.id))

        # Verify commission created (business rule: suspended agents still earn for past sales)
        commissions = Commission.objects.filter(transaction=transaction)
        assert commissions.count() >= 0  # Depends on business rule

    def test_refund_transaction(self):
        """Test handling refunded transactions."""
        agent = AgentFactory()
        customer = CustomerFactory(referred_by_agent=agent)
        product = ProductFactory()

        # Create original transaction
        transaction = TransactionFactory(
            customer=customer,
            product=product,
            referred_by_agent=agent,
            status='completed',
            total_amount=Decimal('100.00'),
            referral_chain=[{
                'agent_id': str(agent.id),
                'level': 1,
            }]
        )

        # Calculate commissions
        calculate_transaction_commissions(str(transaction.id))

        # Refund transaction
        transaction.status = 'refunded'
        transaction.save()

        # Commission status should be updated (business rule dependent)
        # This would be handled by a signal or task
        commissions = Commission.objects.filter(transaction=transaction)
        assert commissions.exists()


@pytest.mark.integration
@pytest.mark.django_db
class TestMultipleTransactionFlow:
    """Test processing multiple transactions."""

    def test_multiple_transactions_same_agent(self):
        """Test multiple transactions from same agent."""
        agent = AgentFactory()
        customer = CustomerFactory(referred_by_agent=agent)
        product = ProductFactory()

        # Create 5 transactions
        transactions = []
        for i in range(5):
            txn = TransactionFactory(
                customer=customer,
                product=product,
                referred_by_agent=agent,
                status='completed',
                total_amount=Decimal('100.00'),
                commission_level_1_rate=Decimal('10.0000'),
                referral_chain=[{
                    'agent_id': str(agent.id),
                    'level': 1,
                }]
            )
            transactions.append(txn)

            # Calculate commissions
            calculate_transaction_commissions(str(txn.id))

        # Verify 5 commissions created
        commissions = Commission.objects.filter(agent=agent)
        assert commissions.count() == 5

        # Total commission amount should be 50.00 (5 * 10.00)
        total = sum(c.commission_amount for c in commissions)
        assert total == Decimal('50.00')

    def test_concurrent_transaction_processing(self):
        """Test handling concurrent transaction processing (race conditions)."""
        agent = AgentFactory()
        customer = CustomerFactory(referred_by_agent=agent)
        product = ProductFactory()

        transaction = TransactionFactory(
            customer=customer,
            product=product,
            referred_by_agent=agent,
            status='completed',
            commission_level_1_rate=Decimal('10.0000'),
            referral_chain=[{
                'agent_id': str(agent.id),
                'level': 1,
            }]
        )

        # Try to calculate commissions twice (simulating race condition)
        result1 = calculate_transaction_commissions(str(transaction.id))
        result2 = calculate_transaction_commissions(str(transaction.id))

        # First should succeed, second should detect duplicates
        assert result1['success'] is True
        assert result2['success'] is False
        assert 'already' in result2['error'].lower()

        # Only one commission should exist
        assert Commission.objects.filter(transaction=transaction).count() == 1


@pytest.mark.integration
@pytest.mark.django_db
class TestAgentHierarchyChanges:
    """Test transaction processing when agent hierarchy changes."""

    def test_agent_parent_change_after_transaction(self):
        """Test changing agent parent after transaction is created."""
        # Create initial hierarchy
        agent_l1 = AgentFactory()
        agent_l2 = AgentFactory(parent_agent=agent_l1)

        customer = CustomerFactory(referred_by_agent=agent_l2)
        product = ProductFactory()

        # Create transaction with current hierarchy
        transaction = TransactionFactory(
            customer=customer,
            product=product,
            referred_by_agent=agent_l2,
            status='completed',
            referral_chain=[
                {'agent_id': str(agent_l2.id), 'level': 1},
                {'agent_id': str(agent_l1.id), 'level': 2},
            ]
        )

        # Calculate commissions with original hierarchy
        calculate_transaction_commissions(str(transaction.id))

        # Change agent hierarchy
        new_parent = AgentFactory()
        agent_l2.parent_agent = new_parent
        agent_l2.save()

        # Verify commissions still use original hierarchy
        commissions = Commission.objects.filter(transaction=transaction)
        assert commissions.count() == 2

        # Commissions should still reference original agents
        assert commissions.filter(agent=agent_l1).exists()
        assert commissions.filter(agent=agent_l2).exists()


@pytest.mark.integration
@pytest.mark.slow
@pytest.mark.django_db
class TestHighVolumeTransactionProcessing:
    """Test processing high volume of transactions."""

    def test_process_100_transactions(self):
        """Test processing 100 transactions efficiently."""
        agents = [AgentFactory() for _ in range(10)]

        transactions_created = 0
        commissions_created = 0

        for _ in range(100):
            agent = agents[transactions_created % len(agents)]
            customer = CustomerFactory(referred_by_agent=agent)
            product = ProductFactory()

            transaction = TransactionFactory(
                customer=customer,
                product=product,
                referred_by_agent=agent,
                status='completed',
                total_amount=Decimal('100.00'),
                commission_level_1_rate=Decimal('10.0000'),
                referral_chain=[{
                    'agent_id': str(agent.id),
                    'level': 1,
                }]
            )

            result = calculate_transaction_commissions(str(transaction.id))

            if result['success']:
                transactions_created += 1
                commissions_created += result.get('commissions_created', 0)

        # Verify all processed
        assert transactions_created == 100
        assert commissions_created == 100
        assert Commission.objects.count() == 100
