"""
Factory classes for Customer models
Provides test data generation for customers
"""

import factory
from factory.django import DjangoModelFactory
from decimal import Decimal
import uuid

from apps.customers.models import Customer
from apps.users.tests.factories import UserFactory


class CustomerFactory(DjangoModelFactory):
    """Factory for creating Customer instances"""

    class Meta:
        model = Customer

    user = factory.SubFactory(UserFactory)
    customer_number = factory.Sequence(lambda n: f'CUST-{n:06d}')
    first_name = factory.Faker('first_name')
    last_name = factory.Faker('last_name')
    email = factory.LazyAttribute(lambda obj: f'{obj.first_name.lower()}.{obj.last_name.lower()}@customer.com')
    phone = factory.Faker('phone_number')
    city = factory.Faker('city')
    address = factory.Faker('address')
    customer_type = 'individual'
    payment_status = 'active'
    is_active = True
    outstanding_balance = Decimal('0.00')
    total_lifetime_value = Decimal('0.00')


class StudentCustomerFactory(CustomerFactory):
    """Factory for creating student customers"""

    customer_type = 'student'
    student_id = factory.Sequence(lambda n: f'STU-{n:06d}')
    enrollment_year = 2023
