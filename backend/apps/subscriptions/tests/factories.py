"""
Factory classes for Subscription models
Provides test data generation for subscriptions and subscription events
"""

import factory
from factory.django import DjangoModelFactory
from decimal import Decimal
from datetime import timedelta
from django.utils import timezone

from apps.subscriptions.models import Subscription, SubscriptionEvent
from apps.customers.tests.factories import CustomerFactory
from apps.users.tests.factories import UserFactory
from apps.products.tests.factories import ProductFactory, ProductPriceFactory
from apps.agents.tests.factories import AgentFactory


class SubscriptionFactory(DjangoModelFactory):
    """Factory for creating Subscription instances"""

    class Meta:
        model = Subscription

    subscription_number = factory.Sequence(lambda n: f'SUB-{n:08d}')
    customer = factory.SubFactory(CustomerFactory)
    user = factory.SubFactory(UserFactory)
    product = factory.SubFactory(ProductFactory)
    product_price = factory.SubFactory(ProductPriceFactory)
    status = 'active'
    billing_period = 'monthly'
    start_date = factory.LazyFunction(timezone.now)
    next_billing_date = factory.LazyFunction(lambda: timezone.now() + timedelta(days=30))
    current_period_start = factory.LazyFunction(timezone.now)
    current_period_end = factory.LazyFunction(lambda: timezone.now() + timedelta(days=30))
    currency = 'USD'
    amount = Decimal('99.99')
    setup_fee = Decimal('0.00')
    trial_amount = Decimal('0.00')
    auto_renewal_enabled = True
    renewal_count = 0
    failed_payment_count = 0
    dunning_level = 0
    total_paid = Decimal('0.00')
    outstanding_balance = Decimal('0.00')
    payment_method = 'stripe'
    payment_gateway = 'stripe'


class TrialSubscriptionFactory(SubscriptionFactory):
    """Factory for creating subscriptions with trial period"""

    status = 'trial'
    is_trial_active = True
    trial_start_date = factory.LazyFunction(timezone.now)
    trial_end_date = factory.LazyFunction(lambda: timezone.now() + timedelta(days=14))
    trial_amount = Decimal('0.00')


class PastDueSubscriptionFactory(SubscriptionFactory):
    """Factory for subscriptions with failed payments"""

    status = 'past_due'
    failed_payment_count = 3
    dunning_level = 3
    outstanding_balance = Decimal('99.99')
    last_failed_payment_date = factory.LazyFunction(timezone.now)
    next_retry_date = factory.LazyFunction(lambda: timezone.now() + timedelta(days=7))


class CancelledSubscriptionFactory(SubscriptionFactory):
    """Factory for cancelled subscriptions"""

    status = 'cancelled'
    auto_renewal_enabled = False
    cancelled_at = factory.LazyFunction(timezone.now)
    cancellation_reason = 'customer_request'
    end_date = factory.LazyFunction(lambda: timezone.now() + timedelta(days=15))


class SubscriptionEventFactory(DjangoModelFactory):
    """Factory for creating SubscriptionEvent instances"""

    class Meta:
        model = SubscriptionEvent

    subscription = factory.SubFactory(SubscriptionFactory)
    event_type = 'created'
    description = factory.Faker('sentence')
    old_value = None
    new_value = factory.LazyFunction(dict)
    metadata = factory.LazyFunction(dict)
    created_by = factory.SubFactory(UserFactory)
