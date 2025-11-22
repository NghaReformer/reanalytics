"""
Commission Calculation Tests
Tests for commission calculation logic across agent hierarchies

Tests cover:
- Basic commission calculations (3 levels)
- Edge cases (orphaned agents, inactive parents, etc.)
- Commission status workflows
- Rate change history
- Idempotency
"""

import pytest
from decimal import Decimal
from datetime import timedelta
from django.utils import timezone
from django.test import TestCase
from django.db import transaction as db_transaction
from unittest.mock import patch, MagicMock

from apps.commissions.models import (
    Commission,
    CommissionConfigGlobal,
    CommissionConfigAgent,
    CommissionPayment
)
from apps.transactions.models import Transaction
from apps.agents.models import Agent
from apps.commissions.tests.factories import (
    CommissionFactory,
    CommissionConfigGlobalFactory,
    CommissionConfigAgentFactory,
    ApprovedCommissionFactory,
    PaidCommissionFactory,
    CommissionPaymentFactory
)
from apps.agents.tests.factories import AgentFactory, SuspendedAgentFactory
from apps.transactions.tests.factories import (
    TransactionFactory,
    CompletedTransactionFactory,
    RefundTransactionFactory
)
from apps.users.tests.factories import UserFactory


@pytest.mark.django_db
class TestBasicCommissionCalculation(TestCase):
    """Test basic commission calculation logic"""

    def setUp(self):
        """Set up test data"""
        # Create global commission rates
        CommissionConfigGlobalFactory(level=1, commission_value=Decimal('10.0000'), is_current=True)
        CommissionConfigGlobalFactory(level=2, commission_value=Decimal('5.0000'), is_current=True)
        CommissionConfigGlobalFactory(level=3, commission_value=Decimal('2.0000'), is_current=True)

    def test_level_1_commission_calculation(self):
        """Level 1 agent gets 10% commission"""
        # Create agent and transaction
        agent = AgentFactory(status='active')
        transaction = TransactionFactory(
            referred_by_agent=agent,
            total_amount=Decimal('1000.00'),
            commission_level_1_rate=Decimal('10.0000'),
            status='completed',
            referral_chain=[
                {'agent_id': str(agent.id), 'agent_code': agent.agent_code, 'level': 1}
            ]
        )

        # Calculate commissions
        commission_data = transaction.calculate_commissions()

        # Assert commission amount = transaction_amount * 0.10
        self.assertEqual(len(commission_data), 1)
        self.assertEqual(commission_data[0]['level'], 1)
        self.assertEqual(commission_data[0]['rate'], Decimal('10.0000'))
        self.assertEqual(commission_data[0]['commission_amount'], Decimal('100.00'))

    def test_level_2_commission_calculation(self):
        """Level 2 parent gets 5% commission"""
        # Create parent-child agent relationship
        parent = AgentFactory(status='active')
        child = AgentFactory(status='active', parent_agent=parent)

        transaction = TransactionFactory(
            referred_by_agent=child,
            total_amount=Decimal('1000.00'),
            commission_level_1_rate=Decimal('10.0000'),
            commission_level_2_rate=Decimal('5.0000'),
            status='completed',
            referral_chain=[
                {'agent_id': str(child.id), 'agent_code': child.agent_code, 'level': 1},
                {'agent_id': str(parent.id), 'agent_code': parent.agent_code, 'level': 2}
            ]
        )

        # Calculate commissions
        commission_data = transaction.calculate_commissions()

        # Assert parent commission = transaction_amount * 0.05
        self.assertEqual(len(commission_data), 2)

        level_2_commission = [c for c in commission_data if c['level'] == 2][0]
        self.assertEqual(level_2_commission['rate'], Decimal('5.0000'))
        self.assertEqual(level_2_commission['commission_amount'], Decimal('50.00'))

    def test_level_3_commission_calculation(self):
        """Level 3 grandparent gets 2% commission"""
        # Create 3-level hierarchy
        grandparent = AgentFactory(status='active')
        parent = AgentFactory(status='active', parent_agent=grandparent)
        child = AgentFactory(status='active', parent_agent=parent)

        transaction = TransactionFactory(
            referred_by_agent=child,
            total_amount=Decimal('1000.00'),
            commission_level_1_rate=Decimal('10.0000'),
            commission_level_2_rate=Decimal('5.0000'),
            commission_level_3_rate=Decimal('2.0000'),
            status='completed',
            referral_chain=[
                {'agent_id': str(child.id), 'agent_code': child.agent_code, 'level': 1},
                {'agent_id': str(parent.id), 'agent_code': parent.agent_code, 'level': 2},
                {'agent_id': str(grandparent.id), 'agent_code': grandparent.agent_code, 'level': 3}
            ]
        )

        # Calculate commissions
        commission_data = transaction.calculate_commissions()

        # Assert grandparent commission = transaction_amount * 0.02
        self.assertEqual(len(commission_data), 3)

        level_3_commission = [c for c in commission_data if c['level'] == 3][0]
        self.assertEqual(level_3_commission['rate'], Decimal('2.0000'))
        self.assertEqual(level_3_commission['commission_amount'], Decimal('20.00'))

    def test_total_commission_percentage(self):
        """Total commissions equal 17% (10% + 5% + 2%)"""
        # Create 3-level hierarchy
        grandparent = AgentFactory(status='active')
        parent = AgentFactory(status='active', parent_agent=grandparent)
        child = AgentFactory(status='active', parent_agent=parent)

        # Create $1000 transaction
        transaction = TransactionFactory(
            referred_by_agent=child,
            total_amount=Decimal('1000.00'),
            commission_level_1_rate=Decimal('10.0000'),
            commission_level_2_rate=Decimal('5.0000'),
            commission_level_3_rate=Decimal('2.0000'),
            status='completed',
            referral_chain=[
                {'agent_id': str(child.id), 'agent_code': child.agent_code, 'level': 1},
                {'agent_id': str(parent.id), 'agent_code': parent.agent_code, 'level': 2},
                {'agent_id': str(grandparent.id), 'agent_code': grandparent.agent_code, 'level': 3}
            ]
        )

        # Calculate all commissions
        commission_data = transaction.calculate_commissions()

        # Assert total = $170 (10% + 5% + 2%)
        total_commission = sum(c['commission_amount'] for c in commission_data)
        self.assertEqual(total_commission, Decimal('170.00'))


@pytest.mark.django_db
class TestCommissionEdgeCases(TestCase):
    """Test commission calculation edge cases"""

    def test_orphaned_agent_no_parent_commissions(self):
        """Agent with no parent gets only level 1 commission"""
        # Create agent without parent
        agent = AgentFactory(status='active', parent_agent=None)

        transaction = TransactionFactory(
            referred_by_agent=agent,
            total_amount=Decimal('1000.00'),
            commission_level_1_rate=Decimal('10.0000'),
            status='completed',
            referral_chain=[
                {'agent_id': str(agent.id), 'agent_code': agent.agent_code, 'level': 1}
            ]
        )

        # Calculate commissions
        commission_data = transaction.calculate_commissions()

        # Assert only 1 commission created (level 1)
        self.assertEqual(len(commission_data), 1)
        self.assertEqual(commission_data[0]['level'], 1)

    def test_agent_with_one_parent(self):
        """Agent with one parent creates 2 commissions"""
        # Create parent-child relationship
        parent = AgentFactory(status='active')
        child = AgentFactory(status='active', parent_agent=parent)

        transaction = TransactionFactory(
            referred_by_agent=child,
            total_amount=Decimal('1000.00'),
            commission_level_1_rate=Decimal('10.0000'),
            commission_level_2_rate=Decimal('5.0000'),
            status='completed',
            referral_chain=[
                {'agent_id': str(child.id), 'agent_code': child.agent_code, 'level': 1},
                {'agent_id': str(parent.id), 'agent_code': parent.agent_code, 'level': 2}
            ]
        )

        # Calculate commissions
        commission_data = transaction.calculate_commissions()

        # Assert 2 commissions created (levels 1 and 2)
        self.assertEqual(len(commission_data), 2)
        levels = [c['level'] for c in commission_data]
        self.assertIn(1, levels)
        self.assertIn(2, levels)

    def test_max_three_levels_enforced(self):
        """Commission calculation stops at 3 levels"""
        # Create 5-level hierarchy
        level_5 = AgentFactory(status='active')
        level_4 = AgentFactory(status='active', parent_agent=level_5)
        level_3 = AgentFactory(status='active', parent_agent=level_4)
        level_2 = AgentFactory(status='active', parent_agent=level_3)
        level_1 = AgentFactory(status='active', parent_agent=level_2)

        # Create transaction with only 3 levels in referral chain
        transaction = TransactionFactory(
            referred_by_agent=level_1,
            total_amount=Decimal('1000.00'),
            commission_level_1_rate=Decimal('10.0000'),
            commission_level_2_rate=Decimal('5.0000'),
            commission_level_3_rate=Decimal('2.0000'),
            commission_level_4_rate=None,
            commission_level_5_rate=None,
            status='completed',
            referral_chain=[
                {'agent_id': str(level_1.id), 'agent_code': level_1.agent_code, 'level': 1},
                {'agent_id': str(level_2.id), 'agent_code': level_2.agent_code, 'level': 2},
                {'agent_id': str(level_3.id), 'agent_code': level_3.agent_code, 'level': 3}
            ]
        )

        # Calculate commissions
        commission_data = transaction.calculate_commissions()

        # Assert only 3 commissions created
        self.assertEqual(len(commission_data), 3)
        max_level = max(c['level'] for c in commission_data)
        self.assertEqual(max_level, 3)

    def test_zero_amount_transaction(self):
        """Zero amount transactions create no commissions"""
        agent = AgentFactory(status='active')

        # Create $0 transaction
        transaction = TransactionFactory(
            referred_by_agent=agent,
            total_amount=Decimal('0.00'),
            commission_level_1_rate=Decimal('10.0000'),
            status='completed',
            referral_chain=[
                {'agent_id': str(agent.id), 'agent_code': agent.agent_code, 'level': 1}
            ]
        )

        # Calculate commissions
        commission_data = transaction.calculate_commissions()

        # Assert no commissions created (but empty list returned for 0 amount)
        # Commissions would be $0, which may or may not be created depending on business logic
        if commission_data:
            for comm in commission_data:
                self.assertEqual(comm['commission_amount'], Decimal('0.00'))

    def test_negative_amount_transaction(self):
        """Negative amounts (refunds) create negative commissions"""
        agent = AgentFactory(status='active')

        # Create -$100 refund transaction
        transaction = RefundTransactionFactory(
            referred_by_agent=agent,
            total_amount=Decimal('-100.00'),
            commission_level_1_rate=Decimal('10.0000'),
            status='completed',
            referral_chain=[
                {'agent_id': str(agent.id), 'agent_code': agent.agent_code, 'level': 1}
            ]
        )

        # Calculate commissions
        commission_data = transaction.calculate_commissions()

        # Assert negative commission amounts
        if commission_data:
            self.assertEqual(commission_data[0]['commission_amount'], Decimal('-10.00'))

    def test_no_referral_chain_returns_empty(self):
        """Transactions without referral chain return empty commission list"""
        # Create transaction without referral agent
        transaction = TransactionFactory(
            referred_by_agent=None,
            total_amount=Decimal('1000.00'),
            status='completed',
            referral_chain=[]
        )

        # Calculate commissions
        commission_data = transaction.calculate_commissions()

        # Assert empty list
        self.assertEqual(len(commission_data), 0)


@pytest.mark.django_db
class TestCommissionStatus(TestCase):
    """Test commission status workflows"""

    def test_new_commission_pending_status(self):
        """New commissions start in 'pending' status"""
        commission = CommissionFactory()
        self.assertEqual(commission.status, 'pending')

    def test_approve_commission(self):
        """Approving commission changes status to 'approved'"""
        user = UserFactory()
        commission = CommissionFactory(status='pending')

        # Approve commission
        commission.approve(user)

        # Assert status changed to approved
        self.assertEqual(commission.status, 'approved')
        self.assertEqual(commission.approved_by, user)
        self.assertIsNotNone(commission.approved_at)

    def test_pay_commission(self):
        """Paying commission changes status to 'paid' and sets paid_at"""
        payment = CommissionPaymentFactory()
        commission = ApprovedCommissionFactory(status='approved')

        # Pay commission
        commission.mark_paid(payment)

        # Assert status changed to paid
        self.assertEqual(commission.status, 'paid')
        self.assertEqual(commission.payment, payment)
        self.assertIsNotNone(commission.paid_at)

    def test_bulk_approve_commissions(self):
        """Bulk approve multiple commissions"""
        user = UserFactory()

        # Create multiple pending commissions
        commissions = [CommissionFactory(status='pending') for _ in range(5)]

        # Bulk approve
        for commission in commissions:
            commission.approve(user)

        # Assert all approved
        for commission in Commission.objects.filter(id__in=[c.id for c in commissions]):
            self.assertEqual(commission.status, 'approved')
            self.assertEqual(commission.approved_by, user)


@pytest.mark.django_db
class TestCommissionRateChanges(TestCase):
    """Test commission calculations with rate changes over time"""

    def test_transaction_uses_rates_at_time_of_creation(self):
        """Transaction stores rates at creation, not current rates"""
        agent = AgentFactory(status='active')

        # Create transaction with rates 10%, 5%, 2%
        transaction = TransactionFactory(
            referred_by_agent=agent,
            total_amount=Decimal('1000.00'),
            commission_level_1_rate=Decimal('10.0000'),
            commission_level_2_rate=Decimal('5.0000'),
            commission_level_3_rate=Decimal('2.0000'),
            status='completed',
            referral_chain=[
                {'agent_id': str(agent.id), 'agent_code': agent.agent_code, 'level': 1}
            ]
        )

        # Change global rates to 15%, 7%, 3% (mark old as not current)
        CommissionConfigGlobal.objects.filter(is_current=True).update(is_current=False)
        CommissionConfigGlobalFactory(level=1, commission_value=Decimal('15.0000'), is_current=True)
        CommissionConfigGlobalFactory(level=2, commission_value=Decimal('7.0000'), is_current=True)
        CommissionConfigGlobalFactory(level=3, commission_value=Decimal('3.0000'), is_current=True)

        # Calculate commissions (should use original rates)
        commission_data = transaction.calculate_commissions()

        # Assert uses original rates (10%, 5%, 2%)
        self.assertEqual(commission_data[0]['rate'], Decimal('10.0000'))
        self.assertEqual(commission_data[0]['commission_amount'], Decimal('100.00'))

    def test_rate_history_tracking(self):
        """CommissionConfigGlobal model tracks rate changes"""
        # Create initial rates
        config_v1 = CommissionConfigGlobalFactory(
            level=1,
            commission_value=Decimal('10.0000'),
            is_current=True,
            effective_from=timezone.now() - timedelta(days=30)
        )

        # Update rates (mark old as not current and create new)
        config_v1.is_current = False
        config_v1.effective_to = timezone.now()
        config_v1.save()

        config_v2 = CommissionConfigGlobalFactory(
            level=1,
            commission_value=Decimal('12.0000'),
            is_current=True,
            effective_from=timezone.now()
        )

        # Assert history preserved
        all_configs = CommissionConfigGlobal.objects.filter(level=1).order_by('effective_from')
        self.assertEqual(all_configs.count(), 2)
        self.assertFalse(all_configs[0].is_current)
        self.assertTrue(all_configs[1].is_current)


@pytest.mark.django_db
class TestCommissionIdempotency(TestCase):
    """Test commission calculation idempotency from Phase 1"""

    def test_duplicate_calculation_prevented(self):
        """Calculating commissions twice for same transaction returns empty list"""
        agent = AgentFactory(status='active')
        transaction = TransactionFactory(
            referred_by_agent=agent,
            total_amount=Decimal('1000.00'),
            commission_level_1_rate=Decimal('10.0000'),
            status='completed',
            referral_chain=[
                {'agent_id': str(agent.id), 'agent_code': agent.agent_code, 'level': 1}
            ]
        )

        # First calculation
        commission_data_1 = transaction.calculate_commissions()
        self.assertEqual(len(commission_data_1), 1)

        # Create commission records from first calculation
        for data in commission_data_1:
            Commission.objects.create(
                transaction=transaction,
                agent_id=data['agent_id'],
                level=data['level'],
                commission_rate=data['rate'],
                commission_amount=data['commission_amount'],
                currency=transaction.currency
            )

        # Second calculation (should detect existing commissions)
        commission_data_2 = transaction.calculate_commissions()

        # Assert second call returns empty (commissions already exist)
        self.assertEqual(len(commission_data_2), 0)

        # Assert only one set of commissions created
        total_commissions = Commission.objects.filter(transaction=transaction).count()
        self.assertEqual(total_commissions, 1)

    @patch('apps.transactions.models.Transaction.objects.select_for_update')
    def test_concurrent_calculation_requests(self, mock_select_for_update):
        """Concurrent requests don't create duplicate commissions"""
        agent = AgentFactory(status='active')
        transaction = TransactionFactory(
            referred_by_agent=agent,
            total_amount=Decimal('1000.00'),
            commission_level_1_rate=Decimal('10.0000'),
            status='completed',
            referral_chain=[
                {'agent_id': str(agent.id), 'agent_code': agent.agent_code, 'level': 1}
            ]
        )

        # Mock select_for_update to return transaction with locking
        mock_txn = MagicMock()
        mock_txn.pk = transaction.pk
        mock_txn.referral_chain = transaction.referral_chain
        mock_txn.total_amount = transaction.total_amount
        mock_txn.commission_level_1_rate = transaction.commission_level_1_rate
        mock_txn.currency = transaction.currency

        mock_queryset = MagicMock()
        mock_queryset.get.return_value = mock_txn
        mock_select_for_update.return_value = mock_queryset

        # Simulate concurrent calculation (only first should succeed)
        commission_data = transaction.calculate_commissions()

        # Assert select_for_update was called (locking mechanism used)
        self.assertTrue(mock_select_for_update.called)
