"""
Factory classes for Agent models
Provides test data generation for agents and agent relationships
"""

import factory
from factory.django import DjangoModelFactory
from faker import Faker
import uuid

from apps.agents.models import Agent, AgentRelationship, generate_agent_code
from apps.users.tests.factories import UserFactory

fake = Faker()


class AgentFactory(DjangoModelFactory):
    """Factory for creating Agent instances"""

    class Meta:
        model = Agent

    user = factory.SubFactory(UserFactory)
    agent_code = factory.LazyFunction(generate_agent_code)
    first_name = factory.Faker('first_name')
    last_name = factory.Faker('last_name')
    email = factory.LazyAttribute(lambda obj: f'{obj.first_name.lower()}.{obj.last_name.lower()}@agent.com')
    phone = factory.Faker('phone_number')
    status = 'active'
    tier_level = 1
    referral_link_slug = factory.LazyAttribute(lambda obj: f'agent-{uuid.uuid4().hex[:8]}')
    verification_status = 'verified'
    payment_email = factory.LazyAttribute(lambda obj: obj.email)
    payment_method = 'bank_transfer'


class PendingAgentFactory(AgentFactory):
    """Factory for creating pending (unverified) agents"""

    status = 'pending'
    verification_status = 'unverified'


class SuspendedAgentFactory(AgentFactory):
    """Factory for creating suspended agents"""

    status = 'suspended'


class AgentRelationshipFactory(DjangoModelFactory):
    """Factory for creating AgentRelationship instances"""

    class Meta:
        model = AgentRelationship

    agent = factory.SubFactory(AgentFactory)
    parent_agent = factory.SubFactory(AgentFactory)
    level = 1
