"""
Factory classes for Product models
Provides test data generation for products and pricing
"""

import factory
from factory.django import DjangoModelFactory
from decimal import Decimal
from django.utils import timezone
import uuid

from apps.products.models import Product, ProductCategory, ProductPrice


class ProductCategoryFactory(DjangoModelFactory):
    """Factory for creating ProductCategory instances"""

    class Meta:
        model = ProductCategory

    name = factory.Faker('word')
    slug = factory.LazyAttribute(lambda obj: f'{obj.name.lower()}-{uuid.uuid4().hex[:6]}')
    description = factory.Faker('sentence')
    is_active = True
    sort_order = 0


class ProductFactory(DjangoModelFactory):
    """Factory for creating Product instances"""

    class Meta:
        model = Product

    category = factory.SubFactory(ProductCategoryFactory)
    name = factory.Faker('catch_phrase')
    slug = factory.LazyAttribute(lambda obj: f'{obj.name.lower().replace(" ", "-")}-{uuid.uuid4().hex[:6]}')
    description = factory.Faker('paragraph')
    product_type = 'course'
    status = 'active'
    duration_days = 30


class ProductPriceFactory(DjangoModelFactory):
    """Factory for creating ProductPrice instances"""

    class Meta:
        model = ProductPrice

    product = factory.SubFactory(ProductFactory)
    price_type = 'monthly'
    currency = 'USD'
    amount = Decimal('99.99')
    setup_fee = Decimal('0.00')
    trial_days = 0
    trial_amount = Decimal('0.00')
    effective_from = factory.LazyFunction(timezone.now)
    effective_to = None
    is_current = True
    version = 1
