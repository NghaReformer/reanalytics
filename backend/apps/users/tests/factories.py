"""
Factory classes for User models
Provides test data generation for users and roles
"""

import factory
from factory.django import DjangoModelFactory
from faker import Faker

from apps.users.models import User, Role, UserRole

fake = Faker()


class UserFactory(DjangoModelFactory):
    """Factory for creating User instances"""

    class Meta:
        model = User
        django_get_or_create = ('email',)

    email = factory.Sequence(lambda n: f'user{n}@test.com')
    first_name = factory.Faker('first_name')
    last_name = factory.Faker('last_name')
    phone = factory.Faker('phone_number')
    is_active = True
    is_staff = False
    is_verified = True
    timezone = 'UTC'
    language = 'en'

    @factory.post_generation
    def password(self, create, extracted, **kwargs):
        """Set password for user"""
        if not create:
            return

        if extracted:
            self.set_password(extracted)
        else:
            self.set_password('testpass123')


class StaffUserFactory(UserFactory):
    """Factory for creating staff users"""

    is_staff = True
    email = factory.Sequence(lambda n: f'staff{n}@test.com')


class SuperUserFactory(UserFactory):
    """Factory for creating superusers"""

    is_staff = True
    is_superuser = True
    email = factory.Sequence(lambda n: f'admin{n}@test.com')


class RoleFactory(DjangoModelFactory):
    """Factory for creating Role instances"""

    class Meta:
        model = Role
        django_get_or_create = ('slug',)

    name = factory.Faker('job')
    slug = factory.LazyAttribute(lambda obj: obj.name.lower().replace(' ', '_'))
    description = factory.Faker('sentence')
    permissions = factory.LazyFunction(dict)


class UserRoleFactory(DjangoModelFactory):
    """Factory for creating UserRole instances"""

    class Meta:
        model = UserRole

    user = factory.SubFactory(UserFactory)
    role = factory.SubFactory(RoleFactory)
    assigned_by = factory.SubFactory(StaffUserFactory)
