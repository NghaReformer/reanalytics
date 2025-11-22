"""
Factory classes for Commission models
Provides test data generation for commissions, configs, and payments
"""

import factory
from factory.django import DjangoModelFactory
from decimal import Decimal
from django.utils import timezone

from apps.commissions.models import (
    Commission,
    CommissionConfigGlobal,
    CommissionConfigAgent,
    CommissionPayment
)
from apps.agents.tests.factories import AgentFactory
from apps.transactions.tests.factories import TransactionFactory
from apps.users.tests.factories import UserFactory


class CommissionConfigGlobalFactory(DjangoModelFactory):
    """Factory for creating global commission configuration"""

    class Meta:
        model = CommissionConfigGlobal

    level = 1
    commission_value = Decimal('10.0000')
    commission_type = 'percentage'
    effective_from = factory.LazyFunction(timezone.now)
    effective_to = None
    is_current = True
    notes = ''


class CommissionConfigAgentFactory(DjangoModelFactory):
    """Factory for creating agent-specific commission configuration"""

    class Meta:
        model = CommissionConfigAgent

    agent = factory.SubFactory(AgentFactory)
    level = 1
    commission_value = Decimal('12.0000')  # Custom rate higher than global
    commission_type = 'percentage'
    effective_from = factory.LazyFunction(timezone.now)
    effective_to = None
    is_current = True
    notes = ''


class CommissionFactory(DjangoModelFactory):
    """Factory for creating Commission instances"""

    class Meta:
        model = Commission

    transaction = factory.SubFactory(TransactionFactory)
    agent = factory.SubFactory(AgentFactory)
    level = 1
    commission_rate = Decimal('10.0000')
    commission_amount = Decimal('10.00')  # 10% of $100
    currency = 'USD'
    status = 'pending'


class ApprovedCommissionFactory(CommissionFactory):
    """Factory for creating approved commissions"""

    status = 'approved'
    approved_by = factory.SubFactory(UserFactory)
    approved_at = factory.LazyFunction(timezone.now)


class PaidCommissionFactory(ApprovedCommissionFactory):
    """Factory for creating paid commissions"""

    status = 'paid'
    paid_at = factory.LazyFunction(timezone.now)


class CommissionPaymentFactory(DjangoModelFactory):
    """Factory for creating commission payment batches"""

    class Meta:
        model = CommissionPayment

    agent = factory.SubFactory(AgentFactory)
    payment_number = factory.Sequence(lambda n: f'PAY-{n:08d}')
    total_amount = Decimal('100.00')
    currency = 'USD'
    payment_method = 'bank_transfer'
    status = 'pending'


class CompletedCommissionPaymentFactory(CommissionPaymentFactory):
    """Factory for completed commission payments"""

    status = 'completed'
    processed_by = factory.SubFactory(UserFactory)
    processed_at = factory.LazyFunction(timezone.now)
    completed_at = factory.LazyFunction(timezone.now)
