"""
Factory classes for Transaction models
Provides test data generation for transactions with commission rates
"""

import factory
from factory.django import DjangoModelFactory
from decimal import Decimal
import uuid

from apps.transactions.models import Transaction
from apps.customers.tests.factories import CustomerFactory
from apps.users.tests.factories import UserFactory
from apps.products.tests.factories import ProductFactory
from apps.agents.tests.factories import AgentFactory


class TransactionFactory(DjangoModelFactory):
    """Factory for creating Transaction instances"""

    class Meta:
        model = Transaction

    transaction_number = factory.Sequence(lambda n: f'TXN-{n:08d}')
    customer = factory.SubFactory(CustomerFactory)
    user = factory.SubFactory(UserFactory)
    product = factory.SubFactory(ProductFactory)
    transaction_type = 'subscription_charge'
    status = 'completed'
    currency = 'USD'
    subtotal = Decimal('100.00')
    tax_amount = Decimal('0.00')
    discount_amount = Decimal('0.00')
    total_amount = Decimal('100.00')
    net_amount = Decimal('100.00')
    payment_method = 'stripe'
    payment_gateway = 'stripe'

    # Commission rates (CRITICAL for testing)
    commission_level_1_rate = Decimal('10.0000')  # 10%
    commission_level_2_rate = Decimal('5.0000')   # 5%
    commission_level_3_rate = Decimal('2.0000')   # 2%
    commission_config_source = 'global_config'
    commission_config_snapshot = factory.LazyFunction(dict)

    # Referral information
    referred_by_agent = factory.SubFactory(AgentFactory)
    referral_chain = factory.LazyFunction(list)


class CompletedTransactionFactory(TransactionFactory):
    """Factory for completed transactions with agent"""

    status = 'completed'

    @factory.post_generation
    def setup_referral_chain(obj, create, extracted, **kwargs):
        """Set up referral chain based on agent hierarchy"""
        if not create:
            return

        if obj.referred_by_agent and not obj.referral_chain:
            # Build referral chain from agent hierarchy
            chain = []
            current_agent = obj.referred_by_agent
            level = 1

            while current_agent and level <= 3:
                chain.append({
                    'agent_id': str(current_agent.id),
                    'agent_code': current_agent.agent_code,
                    'level': level
                })
                current_agent = current_agent.parent_agent
                level += 1

            obj.referral_chain = chain
            obj.save()


class RefundTransactionFactory(TransactionFactory):
    """Factory for refund transactions"""

    transaction_type = 'refund'
    status = 'completed'
    total_amount = Decimal('-100.00')  # Negative amount
    net_amount = Decimal('-100.00')
