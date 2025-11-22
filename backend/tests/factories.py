"""
Test data factories using factory_boy.

These factories generate realistic test data for all major models.
Use these instead of creating model instances manually in tests.
"""

import uuid
from decimal import Decimal
from datetime import timedelta

import factory
from factory import fuzzy
from factory.django import DjangoModelFactory
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.utils.text import slugify

from apps.agents.models import Agent, AgentRelationship
from apps.customers.models import Customer, CustomerLocation, CustomerSatisfaction
from apps.users.models import User, Role, UserRole
from apps.products.models import Product, ProductPrice, ProductCategory
from apps.subscriptions.models import Subscription, SubscriptionEvent
from apps.transactions.models import Transaction
from apps.commissions.models import (
    Commission,
    CommissionConfigGlobal,
    CommissionConfigAgent,
    CommissionPayment,
)
from apps.geography.models import Country, Region
from apps.schools.models import School, SchoolFaculty, Specialization
from apps.payments.models import StripePayment, PayPalPayment, Payout
from apps.quickbooks.models import QuickBooksConnection, QuickBooksEntityMapping
from apps.audit.models import AuditLog

User = get_user_model()


# ============================================================================
# USER FACTORIES
# ============================================================================

class UserFactory(DjangoModelFactory):
    """Factory for creating User instances."""

    class Meta:
        model = User
        django_get_or_create = ('email',)

    id = factory.LazyFunction(uuid.uuid4)
    email = factory.Sequence(lambda n: f'user{n}@example.com')
    first_name = factory.Faker('first_name')
    last_name = factory.Faker('last_name')
    phone = factory.Faker('phone_number')
    timezone = 'UTC'
    language = 'en'
    is_active = True
    is_staff = False
    is_verified = False
    failed_login_attempts = 0

    @factory.post_generation
    def password(self, create, extracted, **kwargs):
        """Set password after user creation."""
        if not create:
            return

        if extracted:
            self.set_password(extracted)
        else:
            self.set_password('testpass123')


class RoleFactory(DjangoModelFactory):
    """Factory for creating Role instances."""

    class Meta:
        model = Role
        django_get_or_create = ('slug',)

    name = factory.Sequence(lambda n: f'Role {n}')
    slug = factory.LazyAttribute(lambda obj: slugify(obj.name))
    description = factory.Faker('sentence')
    permissions = factory.Dict({
        'can_view': True,
        'can_edit': False,
    })


class UserRoleFactory(DjangoModelFactory):
    """Factory for creating UserRole instances."""

    class Meta:
        model = UserRole

    user = factory.SubFactory(UserFactory)
    role = factory.SubFactory(RoleFactory)


# ============================================================================
# GEOGRAPHY FACTORIES
# ============================================================================

class CountryFactory(DjangoModelFactory):
    """Factory for creating Country instances."""

    class Meta:
        model = Country
        django_get_or_create = ('code',)

    code = factory.Sequence(lambda n: f'C{n:02d}')
    name = factory.Faker('country')
    iso_code_2 = factory.LazyAttribute(lambda obj: obj.code[:2].upper())
    iso_code_3 = factory.LazyAttribute(lambda obj: obj.code[:3].upper())
    continent = fuzzy.FuzzyChoice(['Africa', 'Asia', 'Europe', 'North America', 'South America', 'Oceania'])
    phone_code = factory.Faker('random_int', min=1, max=999)
    currency_code = 'USD'
    is_active = True


class RegionFactory(DjangoModelFactory):
    """Factory for creating Region instances."""

    class Meta:
        model = Region

    country = factory.SubFactory(CountryFactory)
    name = factory.Faker('state')
    code = factory.Sequence(lambda n: f'R{n:03d}')
    region_type = 'state'
    parent_region = None


# ============================================================================
# SCHOOL FACTORIES
# ============================================================================

class SchoolFactory(DjangoModelFactory):
    """Factory for creating School instances."""

    class Meta:
        model = School

    name = factory.Faker('company')
    school_code = factory.Sequence(lambda n: f'SCH{n:05d}')
    school_type = fuzzy.FuzzyChoice(['university', 'college', 'high_school'])
    country = factory.SubFactory(CountryFactory)
    city = factory.Faker('city')
    address = factory.Faker('address')
    website = factory.Faker('url')
    is_active = True


class SchoolFacultyFactory(DjangoModelFactory):
    """Factory for creating SchoolFaculty instances."""

    class Meta:
        model = SchoolFaculty

    school = factory.SubFactory(SchoolFactory)
    name = factory.Faker('job')
    code = factory.Sequence(lambda n: f'FAC{n:03d}')


class SpecializationFactory(DjangoModelFactory):
    """Factory for creating Specialization instances."""

    class Meta:
        model = Specialization

    name = factory.Faker('job')
    code = factory.Sequence(lambda n: f'SPEC{n:03d}')


# ============================================================================
# AGENT FACTORIES
# ============================================================================

class AgentFactory(DjangoModelFactory):
    """Factory for creating Agent instances."""

    class Meta:
        model = Agent

    id = factory.LazyFunction(uuid.uuid4)
    user = factory.SubFactory(UserFactory)
    agent_code = factory.LazyFunction(lambda: f"AGT-{uuid.uuid4().hex[:8].upper()}")
    first_name = factory.Faker('first_name')
    last_name = factory.Faker('last_name')
    email = factory.Faker('email')
    phone = factory.Faker('phone_number')
    country = factory.SubFactory(CountryFactory)
    region = factory.SubFactory(RegionFactory)
    city = factory.Faker('city')
    address = factory.Faker('address')
    parent_agent = None
    status = 'active'
    tier_level = 1
    referral_link_slug = factory.LazyAttribute(lambda obj: slugify(f"{obj.agent_code}-{obj.first_name}"))
    verification_status = 'verified'
    verified_at = factory.LazyFunction(timezone.now)


class AgentRelationshipFactory(DjangoModelFactory):
    """Factory for creating AgentRelationship instances."""

    class Meta:
        model = AgentRelationship

    agent = factory.SubFactory(AgentFactory)
    parent_agent = factory.SubFactory(AgentFactory)
    level = 1


# ============================================================================
# CUSTOMER FACTORIES
# ============================================================================

class CustomerFactory(DjangoModelFactory):
    """Factory for creating Customer instances."""

    class Meta:
        model = Customer

    id = factory.LazyFunction(uuid.uuid4)
    customer_number = factory.Sequence(lambda n: f'CUST{n:06d}')
    first_name = factory.Faker('first_name')
    last_name = factory.Faker('last_name')
    email = factory.Faker('email')
    phone = factory.Faker('phone_number')
    country = factory.SubFactory(CountryFactory)
    region_1 = factory.SubFactory(RegionFactory)
    city = factory.Faker('city')
    address = factory.Faker('address')
    postal_code = factory.Faker('postcode')
    customer_type = 'individual'
    payment_status = 'active'
    is_active = True
    referred_by_agent = None
    total_lifetime_value = Decimal('0.00')
    outstanding_balance = Decimal('0.00')


class CustomerLocationFactory(DjangoModelFactory):
    """Factory for creating CustomerLocation instances."""

    class Meta:
        model = CustomerLocation

    customer = factory.SubFactory(CustomerFactory)
    location_type = 'billing'
    country_code = 'US'
    country_name = 'United States'
    city = factory.Faker('city')
    postal_code = factory.Faker('postcode')
    is_primary = True


class CustomerSatisfactionFactory(DjangoModelFactory):
    """Factory for creating CustomerSatisfaction instances."""

    class Meta:
        model = CustomerSatisfaction

    customer = factory.SubFactory(CustomerFactory)
    satisfaction_level = fuzzy.FuzzyInteger(1, 5)
    service_quality = fuzzy.FuzzyInteger(1, 5)
    value_for_money = fuzzy.FuzzyInteger(1, 5)
    would_recommend = True
    feedback_text = factory.Faker('paragraph')
    status = 'pending'


# ============================================================================
# PRODUCT FACTORIES
# ============================================================================

class ProductCategoryFactory(DjangoModelFactory):
    """Factory for creating ProductCategory instances."""

    class Meta:
        model = ProductCategory
        django_get_or_create = ('slug',)

    name = factory.Faker('word')
    slug = factory.LazyAttribute(lambda obj: slugify(obj.name))
    description = factory.Faker('sentence')


class ProductFactory(DjangoModelFactory):
    """Factory for creating Product instances."""

    class Meta:
        model = Product

    id = factory.LazyFunction(uuid.uuid4)
    name = factory.Faker('catch_phrase')
    sku = factory.Sequence(lambda n: f'SKU{n:06d}')
    slug = factory.LazyAttribute(lambda obj: slugify(obj.name))
    description = factory.Faker('paragraph')
    product_type = 'digital'
    status = 'active'
    is_subscription = False
    base_price = Decimal('99.99')
    currency = 'USD'
    tax_rate = Decimal('10.00')


class ProductPriceFactory(DjangoModelFactory):
    """Factory for creating ProductPrice instances."""

    class Meta:
        model = ProductPrice

    product = factory.SubFactory(ProductFactory)
    price = Decimal('99.99')
    currency = 'USD'
    billing_period = 'monthly'
    is_active = True


# ============================================================================
# SUBSCRIPTION FACTORIES
# ============================================================================

class SubscriptionFactory(DjangoModelFactory):
    """Factory for creating Subscription instances."""

    class Meta:
        model = Subscription

    id = factory.LazyFunction(uuid.uuid4)
    subscription_number = factory.Sequence(lambda n: f'SUB{n:08d}')
    customer = factory.SubFactory(CustomerFactory)
    product = factory.SubFactory(ProductFactory, is_subscription=True)
    status = 'active'
    billing_period = 'monthly'
    start_date = factory.LazyFunction(timezone.now)
    next_billing_date = factory.LazyFunction(lambda: timezone.now() + timedelta(days=30))
    currency = 'USD'
    amount = Decimal('99.99')
    auto_renewal_enabled = True
    failed_payment_count = 0
    dunning_level = 0


class SubscriptionEventFactory(DjangoModelFactory):
    """Factory for creating SubscriptionEvent instances."""

    class Meta:
        model = SubscriptionEvent

    subscription = factory.SubFactory(SubscriptionFactory)
    event_type = 'created'
    description = factory.Faker('sentence')


# ============================================================================
# TRANSACTION FACTORIES
# ============================================================================

class TransactionFactory(DjangoModelFactory):
    """Factory for creating Transaction instances."""

    class Meta:
        model = Transaction

    id = factory.LazyFunction(uuid.uuid4)
    transaction_number = factory.Sequence(lambda n: f'TXN{n:010d}')
    customer = factory.SubFactory(CustomerFactory)
    product = factory.SubFactory(ProductFactory)
    transaction_type = 'one_time_purchase'
    status = 'completed'
    currency = 'USD'
    subtotal = Decimal('100.00')
    tax_amount = Decimal('10.00')
    discount_amount = Decimal('0.00')
    total_amount = Decimal('110.00')
    net_amount = Decimal('110.00')
    referred_by_agent = None
    referral_chain = []
    commission_level_1_rate = Decimal('10.0000')
    commission_level_2_rate = Decimal('5.0000')
    commission_level_3_rate = Decimal('2.0000')
    commission_config_source = 'global_config'


# ============================================================================
# COMMISSION FACTORIES
# ============================================================================

class CommissionConfigGlobalFactory(DjangoModelFactory):
    """Factory for creating CommissionConfigGlobal instances."""

    class Meta:
        model = CommissionConfigGlobal

    id = factory.LazyFunction(uuid.uuid4)
    level = 1
    commission_value = Decimal('10.0000')
    commission_type = 'percentage'
    effective_from = factory.LazyFunction(timezone.now)
    effective_to = None
    is_current = True


class CommissionConfigAgentFactory(DjangoModelFactory):
    """Factory for creating CommissionConfigAgent instances."""

    class Meta:
        model = CommissionConfigAgent

    id = factory.LazyFunction(uuid.uuid4)
    agent = factory.SubFactory(AgentFactory)
    level = 1
    commission_value = Decimal('10.0000')
    commission_type = 'percentage'
    effective_from = factory.LazyFunction(timezone.now)
    effective_to = None
    is_current = True


class CommissionFactory(DjangoModelFactory):
    """Factory for creating Commission instances."""

    class Meta:
        model = Commission

    id = factory.LazyFunction(uuid.uuid4)
    transaction = factory.SubFactory(TransactionFactory)
    agent = factory.SubFactory(AgentFactory)
    level = 1
    commission_rate = Decimal('10.0000')
    commission_amount = Decimal('11.00')
    currency = 'USD'
    status = 'pending'


class CommissionPaymentFactory(DjangoModelFactory):
    """Factory for creating CommissionPayment instances."""

    class Meta:
        model = CommissionPayment

    id = factory.LazyFunction(uuid.uuid4)
    agent = factory.SubFactory(AgentFactory)
    payment_number = factory.Sequence(lambda n: f'PAY{n:08d}')
    total_amount = Decimal('1000.00')
    currency = 'USD'
    payment_method = 'bank_transfer'
    status = 'pending'


# ============================================================================
# PAYMENT FACTORIES
# ============================================================================

class StripePaymentFactory(DjangoModelFactory):
    """Factory for creating StripePayment instances."""

    class Meta:
        model = StripePayment

    id = factory.LazyFunction(uuid.uuid4)
    stripe_payment_intent_id = factory.Sequence(lambda n: f'pi_test_{n}')
    amount = Decimal('110.00')
    currency = 'usd'
    status = 'succeeded'
    customer_email = factory.Faker('email')


class PayPalPaymentFactory(DjangoModelFactory):
    """Factory for creating PayPalPayment instances."""

    class Meta:
        model = PayPalPayment

    id = factory.LazyFunction(uuid.uuid4)
    paypal_order_id = factory.Sequence(lambda n: f'ORDER-TEST-{n}')
    amount = Decimal('110.00')
    currency = 'USD'
    status = 'COMPLETED'
    payer_email = factory.Faker('email')


class PayoutFactory(DjangoModelFactory):
    """Factory for creating Payout instances."""

    class Meta:
        model = Payout

    id = factory.LazyFunction(uuid.uuid4)
    agent = factory.SubFactory(AgentFactory)
    payout_number = factory.Sequence(lambda n: f'PAYOUT{n:06d}')
    amount = Decimal('500.00')
    currency = 'USD'
    payment_method = 'stripe'
    status = 'pending'


# ============================================================================
# QUICKBOOKS FACTORIES
# ============================================================================

class QuickBooksConnectionFactory(DjangoModelFactory):
    """Factory for creating QuickBooksConnection instances."""

    class Meta:
        model = QuickBooksConnection

    id = factory.LazyFunction(uuid.uuid4)
    realm_id = factory.Sequence(lambda n: f'realm_{n}')
    access_token = 'test_access_token'
    refresh_token = 'test_refresh_token'
    token_expires_at = factory.LazyFunction(lambda: timezone.now() + timedelta(hours=1))
    is_active = True


class QuickBooksEntityMappingFactory(DjangoModelFactory):
    """Factory for creating QuickBooksEntityMapping instances."""

    class Meta:
        model = QuickBooksEntityMapping

    connection = factory.SubFactory(QuickBooksConnectionFactory)
    entity_type = 'customer'
    local_id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    quickbooks_id = factory.Sequence(lambda n: f'qb_{n}')
    sync_status = 'synced'


# ============================================================================
# AUDIT FACTORIES
# ============================================================================

class AuditLogFactory(DjangoModelFactory):
    """Factory for creating AuditLog instances."""

    class Meta:
        model = AuditLog

    id = factory.LazyFunction(uuid.uuid4)
    user = factory.SubFactory(UserFactory)
    action = fuzzy.FuzzyChoice(['create', 'update', 'delete', 'view'])
    model_name = 'Transaction'
    object_id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    changes = factory.Dict({'field': 'value'})
    ip_address = factory.Faker('ipv4')
    user_agent = factory.Faker('user_agent')
