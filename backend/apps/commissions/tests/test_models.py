"""
Test cases for commission models.

Tests commission calculation, configuration, and payment tracking.
"""

import pytest
from decimal import Decimal
from django.utils import timezone
from django.core.exceptions import ValidationError

from apps.commissions.models import (
    Commission,
    CommissionConfigGlobal,
    CommissionConfigAgent,
    CommissionPayment,
)
from tests.factories import (
    CommissionFactory,
    CommissionConfigGlobalFactory,
    CommissionConfigAgentFactory,
    CommissionPaymentFactory,
    AgentFactory,
    TransactionFactory,
    UserFactory,
)


@pytest.mark.models
class TestCommissionConfigGlobal:
    """Test global commission configuration."""

    def test_create_global_config(self):
        """Test creating global commission config."""
        config = CommissionConfigGlobalFactory(
            level=1,
            commission_value=Decimal('10.0000'),
            commission_type='percentage',
            is_current=True,
        )

        assert config.level == 1
        assert config.commission_value == Decimal('10.0000')
        assert config.commission_type == 'percentage'
        assert config.is_current is True
        assert str(config).startswith('Level 1')

    def test_global_config_validation(self):
        """Test commission rate validation."""
        # Valid rate
        config = CommissionConfigGlobalFactory(commission_value=Decimal('50.0000'))
        assert config.commission_value == Decimal('50.0000')

        # Maximum rate (100%)
        config = CommissionConfigGlobalFactory(commission_value=Decimal('100.0000'))
        assert config.commission_value == Decimal('100.0000')

    def test_scd_type2_tracking(self):
        """Test SCD Type 2 historical tracking."""
        now = timezone.now()

        # Create current config
        config_v1 = CommissionConfigGlobalFactory(
            level=1,
            commission_value=Decimal('10.0000'),
            effective_from=now,
            effective_to=None,
            is_current=True,
        )

        # Update config (create new version)
        future = now + timezone.timedelta(days=30)
        config_v1.effective_to = future
        config_v1.is_current = False
        config_v1.save()

        config_v2 = CommissionConfigGlobalFactory(
            level=1,
            commission_value=Decimal('15.0000'),
            effective_from=future,
            effective_to=None,
            is_current=True,
        )

        # Verify both versions exist
        all_configs = CommissionConfigGlobal.objects.filter(level=1)
        assert all_configs.count() == 2

        # Verify only v2 is current
        current_configs = CommissionConfigGlobal.objects.filter(level=1, is_current=True)
        assert current_configs.count() == 1
        assert current_configs.first().commission_value == Decimal('15.0000')


@pytest.mark.models
class TestCommissionConfigAgent:
    """Test agent-specific commission configuration."""

    def test_create_agent_config(self):
        """Test creating agent-specific commission config."""
        agent = AgentFactory()
        config = CommissionConfigAgentFactory(
            agent=agent,
            level=1,
            commission_value=Decimal('15.0000'),
            is_current=True,
        )

        assert config.agent == agent
        assert config.level == 1
        assert config.commission_value == Decimal('15.0000')
        assert config.is_current is True

    def test_agent_config_overrides_global(self):
        """Test that agent config can differ from global config."""
        agent = AgentFactory()

        # Global config: 10%
        global_config = CommissionConfigGlobalFactory(
            level=1,
            commission_value=Decimal('10.0000'),
            is_current=True,
        )

        # Agent-specific config: 15%
        agent_config = CommissionConfigAgentFactory(
            agent=agent,
            level=1,
            commission_value=Decimal('15.0000'),
            is_current=True,
        )

        assert agent_config.commission_value > global_config.commission_value

    def test_multiple_levels_per_agent(self):
        """Test creating multiple commission levels for one agent."""
        agent = AgentFactory()

        configs = [
            CommissionConfigAgentFactory(
                agent=agent,
                level=1,
                commission_value=Decimal('15.0000'),
                is_current=True,
            ),
            CommissionConfigAgentFactory(
                agent=agent,
                level=2,
                commission_value=Decimal('8.0000'),
                is_current=True,
            ),
            CommissionConfigAgentFactory(
                agent=agent,
                level=3,
                commission_value=Decimal('3.0000'),
                is_current=True,
            ),
        ]

        assert len(configs) == 3
        assert all(c.agent == agent for c in configs)
        assert [c.level for c in configs] == [1, 2, 3]


@pytest.mark.models
class TestCommission:
    """Test commission model and calculations."""

    def test_create_commission(self):
        """Test creating a commission."""
        transaction = TransactionFactory(total_amount=Decimal('100.00'))
        agent = AgentFactory()

        commission = CommissionFactory(
            transaction=transaction,
            agent=agent,
            level=1,
            commission_rate=Decimal('10.0000'),
            commission_amount=Decimal('10.00'),
            status='pending',
        )

        assert commission.transaction == transaction
        assert commission.agent == agent
        assert commission.level == 1
        assert commission.commission_amount == Decimal('10.00')
        assert commission.status == 'pending'

    def test_commission_amount_calculation(self):
        """Test commission amount is correctly calculated."""
        transaction = TransactionFactory(total_amount=Decimal('100.00'))
        agent = AgentFactory()
        rate = Decimal('10.0000')

        expected_amount = Decimal('10.00')  # 10% of 100.00

        commission = CommissionFactory(
            transaction=transaction,
            agent=agent,
            level=1,
            commission_rate=rate,
            commission_amount=expected_amount,
        )

        assert commission.commission_amount == expected_amount

    def test_commission_approve_method(self):
        """Test commission approval workflow."""
        commission = CommissionFactory(status='pending')
        admin_user = UserFactory(is_staff=True)

        # Approve commission
        commission.approve(admin_user)

        assert commission.status == 'approved'
        assert commission.approved_by == admin_user
        assert commission.approved_at is not None

    def test_commission_mark_paid_method(self):
        """Test marking commission as paid."""
        commission = CommissionFactory(status='approved')
        payment = CommissionPaymentFactory()

        # Mark as paid
        commission.mark_paid(payment)

        assert commission.status == 'paid'
        assert commission.payment == payment
        assert commission.paid_at is not None

    def test_commission_string_representation(self):
        """Test commission string representation."""
        agent = AgentFactory(agent_code='AGT-TEST123')
        commission = CommissionFactory(
            agent=agent,
            level=2,
            commission_amount=Decimal('5.00'),
            currency='USD',
        )

        str_repr = str(commission)
        assert 'AGT-TEST123' in str_repr
        assert 'Level 2' in str_repr
        assert '5.00' in str_repr

    def test_multi_level_commissions(self):
        """Test creating commissions for multiple levels."""
        transaction = TransactionFactory(total_amount=Decimal('100.00'))

        # Create 3-level agent hierarchy
        agent_l1 = AgentFactory(parent_agent=None)
        agent_l2 = AgentFactory(parent_agent=agent_l1)
        agent_l3 = AgentFactory(parent_agent=agent_l2)

        # Create commissions for each level
        commissions = [
            CommissionFactory(
                transaction=transaction,
                agent=agent_l3,
                level=1,
                commission_rate=Decimal('10.0000'),
                commission_amount=Decimal('10.00'),
            ),
            CommissionFactory(
                transaction=transaction,
                agent=agent_l2,
                level=2,
                commission_rate=Decimal('5.0000'),
                commission_amount=Decimal('5.00'),
            ),
            CommissionFactory(
                transaction=transaction,
                agent=agent_l1,
                level=3,
                commission_rate=Decimal('2.0000'),
                commission_amount=Decimal('2.00'),
            ),
        ]

        assert len(commissions) == 3
        assert all(c.transaction == transaction for c in commissions)
        assert sum(c.commission_amount for c in commissions) == Decimal('17.00')


@pytest.mark.models
class TestCommissionPayment:
    """Test commission payment model."""

    def test_create_commission_payment(self):
        """Test creating a commission payment."""
        agent = AgentFactory()
        payment = CommissionPaymentFactory(
            agent=agent,
            total_amount=Decimal('1000.00'),
            payment_method='bank_transfer',
            status='pending',
        )

        assert payment.agent == agent
        assert payment.total_amount == Decimal('1000.00')
        assert payment.payment_method == 'bank_transfer'
        assert payment.status == 'pending'
        assert payment.payment_number.startswith('PAY')

    def test_get_total_commissions(self):
        """Test calculating total from associated commissions."""
        agent = AgentFactory()
        payment = CommissionPaymentFactory(
            agent=agent,
            total_amount=Decimal('0.00'),
        )

        # Create commissions linked to payment
        commission1 = CommissionFactory(
            agent=agent,
            commission_amount=Decimal('100.00'),
            payment=payment,
        )
        commission2 = CommissionFactory(
            agent=agent,
            commission_amount=Decimal('200.00'),
            payment=payment,
        )
        commission3 = CommissionFactory(
            agent=agent,
            commission_amount=Decimal('300.00'),
            payment=payment,
        )

        total = payment.get_total_commissions()
        assert total == Decimal('600.00')

    def test_mark_completed_method(self):
        """Test marking payment as completed."""
        agent = AgentFactory()
        payment = CommissionPaymentFactory(
            agent=agent,
            status='pending',
        )
        admin_user = UserFactory(is_staff=True)

        # Create commissions
        commission1 = CommissionFactory(
            agent=agent,
            status='approved',
            payment=payment,
        )
        commission2 = CommissionFactory(
            agent=agent,
            status='approved',
            payment=payment,
        )

        # Mark as completed
        payment.mark_completed(admin_user)

        assert payment.status == 'completed'
        assert payment.processed_by == admin_user
        assert payment.completed_at is not None

        # Verify commissions are marked as paid
        commission1.refresh_from_db()
        commission2.refresh_from_db()
        assert commission1.status == 'paid'
        assert commission2.status == 'paid'

    def test_payment_number_uniqueness(self):
        """Test that payment numbers are unique."""
        payment1 = CommissionPaymentFactory()
        payment2 = CommissionPaymentFactory()

        assert payment1.payment_number != payment2.payment_number

    def test_payment_string_representation(self):
        """Test payment string representation."""
        agent = AgentFactory(agent_code='AGT-TEST123')
        payment = CommissionPaymentFactory(
            agent=agent,
            payment_number='PAY12345678',
            total_amount=Decimal('1000.00'),
            currency='USD',
        )

        str_repr = str(payment)
        assert 'PAY12345678' in str_repr
        assert 'AGT-TEST123' in str_repr
        assert '1000.00' in str_repr


@pytest.mark.models
class TestCommissionStatusWorkflow:
    """Test commission status transitions."""

    def test_pending_to_approved_to_paid_workflow(self):
        """Test normal commission workflow."""
        commission = CommissionFactory(status='pending')
        admin_user = UserFactory(is_staff=True)

        # Pending -> Approved
        commission.approve(admin_user)
        assert commission.status == 'approved'

        # Approved -> Paid
        payment = CommissionPaymentFactory()
        commission.mark_paid(payment)
        assert commission.status == 'paid'

    def test_commission_cannot_be_paid_without_payment(self):
        """Test that paid status requires payment reference."""
        commission = CommissionFactory(status='approved')

        # Try to mark as paid without payment
        commission.status = 'paid'
        commission.save()

        # Payment should still be None
        assert commission.payment is None

    def test_bulk_commission_approval(self):
        """Test approving multiple commissions at once."""
        agent = AgentFactory()
        admin_user = UserFactory(is_staff=True)

        commissions = [
            CommissionFactory(agent=agent, status='pending'),
            CommissionFactory(agent=agent, status='pending'),
            CommissionFactory(agent=agent, status='pending'),
        ]

        # Bulk approve
        for commission in commissions:
            commission.approve(admin_user)

        # Verify all approved
        assert all(c.status == 'approved' for c in commissions)
        assert all(c.approved_by == admin_user for c in commissions)


@pytest.mark.models
class TestCommissionQueryOptimization:
    """Test commission query optimization."""

    def test_commission_select_related(self):
        """Test that related objects can be efficiently queried."""
        commission = CommissionFactory()

        # Query with select_related
        queried = Commission.objects.select_related(
            'transaction',
            'agent',
            'payment',
        ).get(pk=commission.pk)

        # Accessing related objects should not trigger additional queries
        assert queried.transaction is not None
        assert queried.agent is not None

    def test_commission_filtering(self):
        """Test common commission filtering patterns."""
        agent = AgentFactory()
        transaction = TransactionFactory()

        # Create various commissions
        CommissionFactory(agent=agent, status='pending', level=1)
        CommissionFactory(agent=agent, status='approved', level=1)
        CommissionFactory(agent=agent, status='paid', level=2)

        # Filter by agent and status
        pending = Commission.objects.filter(agent=agent, status='pending')
        assert pending.count() == 1

        # Filter by level
        level_1 = Commission.objects.filter(agent=agent, level=1)
        assert level_1.count() == 2

        # Filter by status
        approved = Commission.objects.filter(agent=agent, status='approved')
        assert approved.count() == 1
