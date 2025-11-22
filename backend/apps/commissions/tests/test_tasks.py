"""
Test cases for commission Celery tasks.

Tests background task execution for commission calculations and payments.
"""

import pytest
from decimal import Decimal
from unittest.mock import patch, Mock
from django.utils import timezone

from apps.commissions.models import Commission, CommissionPayment
from apps.commissions.tasks import (
    calculate_transaction_commissions,
    process_weekly_commission_payments,
)
from tests.factories import (
    TransactionFactory,
    AgentFactory,
    CommissionFactory,
    CommissionPaymentFactory,
)
from tests.utils import create_agent_hierarchy, create_transaction_with_commissions


@pytest.mark.tasks
@pytest.mark.django_db
class TestCalculateTransactionCommissions:
    """Test commission calculation task."""

    def test_calculate_commissions_for_simple_transaction(self):
        """Test calculating commissions for a transaction with 1-level referral."""
        # Create agent and transaction
        agent = AgentFactory(status='active')
        transaction = TransactionFactory(
            referred_by_agent=agent,
            status='completed',
            total_amount=Decimal('100.00'),
            commission_level_1_rate=Decimal('10.0000'),
            referral_chain=[{
                'agent_id': str(agent.id),
                'agent_code': agent.agent_code,
                'level': 1,
            }]
        )

        # Execute task
        result = calculate_transaction_commissions(str(transaction.id))

        assert result['success'] is True
        assert result['commissions_created'] == 1

        # Verify commission was created
        commission = Commission.objects.get(transaction=transaction)
        assert commission.agent == agent
        assert commission.level == 1
        assert commission.commission_amount == Decimal('10.00')  # 10% of 100
        assert commission.status == 'pending'

    def test_calculate_commissions_multi_level(self):
        """Test calculating commissions for multi-level referral chain."""
        # Create 3-level hierarchy
        hierarchy = create_agent_hierarchy(levels=3)
        agent_l3 = hierarchy['level_3']

        # Build referral chain
        referral_chain = [
            {'agent_id': str(hierarchy['level_3'].id), 'level': 1},
            {'agent_id': str(hierarchy['level_2'].id), 'level': 2},
            {'agent_id': str(hierarchy['level_1'].id), 'level': 3},
        ]

        transaction = TransactionFactory(
            referred_by_agent=agent_l3,
            status='completed',
            total_amount=Decimal('100.00'),
            commission_level_1_rate=Decimal('10.0000'),
            commission_level_2_rate=Decimal('5.0000'),
            commission_level_3_rate=Decimal('2.0000'),
            referral_chain=referral_chain,
        )

        # Execute task
        result = calculate_transaction_commissions(str(transaction.id))

        assert result['success'] is True
        assert result['commissions_created'] == 3

        # Verify all commissions created
        commissions = Commission.objects.filter(transaction=transaction).order_by('level')
        assert commissions.count() == 3

        # Verify amounts
        assert commissions[0].commission_amount == Decimal('10.00')  # Level 1: 10%
        assert commissions[1].commission_amount == Decimal('5.00')   # Level 2: 5%
        assert commissions[2].commission_amount == Decimal('2.00')   # Level 3: 2%

    def test_prevent_duplicate_commissions(self):
        """Test that commissions cannot be calculated twice for same transaction."""
        transaction = TransactionFactory(
            status='completed',
            total_amount=Decimal('100.00'),
        )

        # Create existing commission
        CommissionFactory(transaction=transaction)

        # Try to calculate again
        result = calculate_transaction_commissions(str(transaction.id))

        assert result['success'] is False
        assert 'already calculated' in result['error'].lower()

    def test_skip_non_completed_transactions(self):
        """Test that commissions are only calculated for completed transactions."""
        transaction = TransactionFactory(status='pending')

        result = calculate_transaction_commissions(str(transaction.id))

        assert result['success'] is False
        assert 'not completed' in result['error'].lower()

        # Verify no commissions created
        assert Commission.objects.filter(transaction=transaction).count() == 0

    def test_handle_missing_referral_chain(self):
        """Test handling transactions without referral chain."""
        transaction = TransactionFactory(
            status='completed',
            referral_chain=[],
        )

        result = calculate_transaction_commissions(str(transaction.id))

        assert result['success'] is False
        assert 'no referral chain' in result['error'].lower()

    def test_handle_nonexistent_transaction(self):
        """Test handling invalid transaction ID."""
        fake_id = '00000000-0000-0000-0000-000000000000'

        result = calculate_transaction_commissions(fake_id)

        assert result['success'] is False
        assert 'not found' in result['error'].lower()

    @patch('apps.commissions.tasks.logger')
    def test_database_locking(self, mock_logger):
        """Test that task uses database locking to prevent race conditions."""
        transaction = TransactionFactory(status='completed')

        # Simulate lock acquisition failure
        with patch('apps.commissions.models.Transaction.objects.select_for_update') as mock_select:
            mock_select.side_effect = Exception('Lock failed')

            # Task should retry on lock failure
            with pytest.raises(Exception):
                calculate_transaction_commissions(str(transaction.id))


@pytest.mark.tasks
@pytest.mark.django_db
class TestProcessWeeklyCommissionPayments:
    """Test weekly commission payment processing task."""

    def test_process_approved_commissions(self):
        """Test creating payments for approved commissions."""
        agent = AgentFactory()

        # Create approved commissions
        commissions = [
            CommissionFactory(
                agent=agent,
                status='approved',
                commission_amount=Decimal('100.00'),
            ),
            CommissionFactory(
                agent=agent,
                status='approved',
                commission_amount=Decimal('200.00'),
            ),
            CommissionFactory(
                agent=agent,
                status='approved',
                commission_amount=Decimal('300.00'),
            ),
        ]

        # Execute task
        result = process_weekly_commission_payments()

        assert result['success'] is True
        assert result['payments_created'] >= 1

        # Verify payment was created
        payment = CommissionPayment.objects.get(agent=agent)
        assert payment.total_amount == Decimal('600.00')
        assert payment.status == 'pending'

        # Verify commissions are linked to payment
        for commission in commissions:
            commission.refresh_from_db()
            assert commission.payment == payment

    def test_skip_pending_commissions(self):
        """Test that pending commissions are not included in payments."""
        agent = AgentFactory()

        # Create pending commission
        CommissionFactory(
            agent=agent,
            status='pending',
            commission_amount=Decimal('100.00'),
        )

        result = process_weekly_commission_payments()

        # No payment should be created for pending commissions
        assert CommissionPayment.objects.filter(agent=agent).count() == 0

    def test_minimum_payout_threshold(self):
        """Test that payments are only created if amount exceeds threshold."""
        agent = AgentFactory()

        # Create small approved commission (below threshold)
        CommissionFactory(
            agent=agent,
            status='approved',
            commission_amount=Decimal('5.00'),  # Below minimum
        )

        result = process_weekly_commission_payments(min_payout=Decimal('50.00'))

        # No payment should be created
        assert CommissionPayment.objects.filter(agent=agent).count() == 0

    def test_group_commissions_by_agent(self):
        """Test that commissions are grouped by agent in separate payments."""
        agent1 = AgentFactory()
        agent2 = AgentFactory()

        # Create commissions for both agents
        CommissionFactory(agent=agent1, status='approved', commission_amount=Decimal('100.00'))
        CommissionFactory(agent=agent2, status='approved', commission_amount=Decimal('200.00'))

        result = process_weekly_commission_payments()

        # Two separate payments should be created
        assert CommissionPayment.objects.count() == 2
        assert CommissionPayment.objects.filter(agent=agent1).exists()
        assert CommissionPayment.objects.filter(agent=agent2).exists()

    @patch('apps.commissions.tasks.send_commission_payment_notification')
    def test_send_notification_on_payment_creation(self, mock_send_notification):
        """Test that notifications are sent when payments are created."""
        agent = AgentFactory()
        CommissionFactory(
            agent=agent,
            status='approved',
            commission_amount=Decimal('100.00'),
        )

        process_weekly_commission_payments()

        # Verify notification was called
        assert mock_send_notification.called


@pytest.mark.tasks
@pytest.mark.slow
@pytest.mark.django_db
class TestCommissionTaskPerformance:
    """Test commission task performance with large datasets."""

    def test_bulk_commission_calculation(self):
        """Test calculating commissions for many transactions efficiently."""
        # Create 100 transactions
        transactions = []
        for _ in range(100):
            agent = AgentFactory()
            txn = TransactionFactory(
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

        # Calculate commissions for all
        for txn in transactions:
            calculate_transaction_commissions(str(txn.id))

        # Verify all commissions created
        assert Commission.objects.count() == 100

    def test_payment_processing_with_many_commissions(self):
        """Test payment processing with large number of commissions."""
        agent = AgentFactory()

        # Create 1000 approved commissions
        for _ in range(1000):
            CommissionFactory(
                agent=agent,
                status='approved',
                commission_amount=Decimal('1.00'),
            )

        # Process payments
        result = process_weekly_commission_payments()

        assert result['success'] is True

        # Verify single payment with aggregated amount
        payment = CommissionPayment.objects.get(agent=agent)
        assert payment.total_amount == Decimal('1000.00')


@pytest.mark.tasks
@pytest.mark.django_db
class TestCommissionTaskErrorHandling:
    """Test error handling in commission tasks."""

    def test_handle_invalid_agent_in_referral_chain(self):
        """Test handling invalid agent IDs in referral chain."""
        transaction = TransactionFactory(
            status='completed',
            referral_chain=[{
                'agent_id': '00000000-0000-0000-0000-000000000000',  # Invalid
                'level': 1,
            }]
        )

        result = calculate_transaction_commissions(str(transaction.id))

        # Should handle gracefully
        assert result is not None

    def test_handle_database_errors(self):
        """Test handling database errors during commission creation."""
        transaction = TransactionFactory(status='completed')

        with patch('apps.commissions.models.Commission.objects.create') as mock_create:
            mock_create.side_effect = Exception('Database error')

            # Task should handle error
            with pytest.raises(Exception):
                calculate_transaction_commissions(str(transaction.id))

    @patch('apps.commissions.tasks.logger')
    def test_logging_on_errors(self, mock_logger):
        """Test that errors are properly logged."""
        fake_id = '00000000-0000-0000-0000-000000000000'

        calculate_transaction_commissions(fake_id)

        # Verify error was logged
        assert mock_logger.error.called
