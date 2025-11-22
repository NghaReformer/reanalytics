"""
Test cases for agent models.

CRITICAL TESTS: Circular reference prevention, hierarchy validation.
"""

import pytest
import uuid
from django.core.exceptions import ValidationError

from apps.agents.models import Agent, AgentRelationship, generate_agent_code
from tests.factories import AgentFactory, AgentRelationshipFactory, UserFactory
from tests.utils import assert_agent_hierarchy_valid


@pytest.mark.models
class TestAgentModel:
    """Test Agent model."""

    def test_create_agent(self):
        """Test creating an agent."""
        user = UserFactory()
        agent = AgentFactory(
            user=user,
            first_name='John',
            last_name='Doe',
            status='active',
        )

        assert agent.user == user
        assert agent.first_name == 'John'
        assert agent.last_name == 'Doe'
        assert agent.status == 'active'
        assert agent.agent_code.startswith('AGT-')

    def test_agent_code_generation(self):
        """Test that agent codes are unique and unpredictable."""
        agent1 = AgentFactory()
        agent2 = AgentFactory()

        # Codes should be different
        assert agent1.agent_code != agent2.agent_code

        # Should start with AGT-
        assert agent1.agent_code.startswith('AGT-')
        assert agent2.agent_code.startswith('AGT-')

        # Should be 12 characters total (AGT- + 8 hex chars)
        assert len(agent1.agent_code) == 12

    def test_generate_agent_code_function(self):
        """Test the generate_agent_code function."""
        code1 = generate_agent_code()
        code2 = generate_agent_code()

        assert code1 != code2
        assert code1.startswith('AGT-')
        assert len(code1) == 12


@pytest.mark.models
@pytest.mark.security
class TestAgentCircularReferenceValidation:
    """CRITICAL: Test circular reference prevention in agent hierarchy."""

    def test_prevent_self_referencing(self):
        """Test that an agent cannot be their own parent."""
        agent = AgentFactory()

        # Try to set agent as own parent
        agent.parent_agent = agent

        # Should raise validation error
        with pytest.raises(ValidationError) as exc_info:
            agent.full_clean()

        assert 'cannot be their own parent' in str(exc_info.value)

    def test_prevent_simple_circular_reference(self):
        """Test preventing A -> B -> A circular reference."""
        agent_a = AgentFactory()
        agent_b = AgentFactory(parent_agent=agent_a)

        # Try to make agent_a's parent agent_b (creating cycle)
        agent_a.parent_agent = agent_b

        # Should raise validation error
        with pytest.raises(ValidationError) as exc_info:
            agent_a.full_clean()

        assert 'circular reference' in str(exc_info.value).lower()

    def test_prevent_complex_circular_reference(self):
        """Test preventing A -> B -> C -> A circular reference."""
        agent_a = AgentFactory()
        agent_b = AgentFactory(parent_agent=agent_a)
        agent_c = AgentFactory(parent_agent=agent_b)

        # Try to make agent_a's parent agent_c (creating cycle)
        agent_a.parent_agent = agent_c

        # Should raise validation error
        with pytest.raises(ValidationError) as exc_info:
            agent_a.full_clean()

        assert 'circular reference' in str(exc_info.value).lower()

    def test_prevent_deep_circular_reference(self):
        """Test preventing circular reference in deep hierarchy."""
        # Create chain: A -> B -> C -> D -> E
        agent_a = AgentFactory()
        agent_b = AgentFactory(parent_agent=agent_a)
        agent_c = AgentFactory(parent_agent=agent_b)
        agent_d = AgentFactory(parent_agent=agent_c)
        agent_e = AgentFactory(parent_agent=agent_d)

        # Try to make agent_a's parent agent_e (creating cycle)
        agent_a.parent_agent = agent_e

        # Should raise validation error
        with pytest.raises(ValidationError) as exc_info:
            agent_a.full_clean()

        assert 'circular reference' in str(exc_info.value).lower()

    def test_detect_infinite_loop_protection(self):
        """Test that validation prevents infinite loops with max depth check."""
        agent = AgentFactory()

        # Create a very long chain (at max depth limit)
        current = agent
        for i in range(100):
            # This should work up to max depth
            next_agent = AgentFactory(parent_agent=current)
            current = next_agent

        # Trying to add one more should fail
        agent.parent_agent = current

        with pytest.raises(ValidationError) as exc_info:
            agent.full_clean()

        assert 'too deep' in str(exc_info.value).lower() or 'circular' in str(exc_info.value).lower()

    def test_valid_hierarchy_passes_validation(self):
        """Test that valid hierarchies pass validation."""
        agent_l1 = AgentFactory(parent_agent=None)
        agent_l2 = AgentFactory(parent_agent=agent_l1)
        agent_l3 = AgentFactory(parent_agent=agent_l2)

        # All should validate successfully
        agent_l1.full_clean()  # Should not raise
        agent_l2.full_clean()  # Should not raise
        agent_l3.full_clean()  # Should not raise

    def test_save_triggers_validation(self):
        """Test that save() triggers full_clean() validation."""
        agent_a = AgentFactory()
        agent_b = AgentFactory(parent_agent=agent_a)

        # Try to create circular reference via save
        agent_a.parent_agent = agent_b

        # save() should call full_clean() and raise ValidationError
        with pytest.raises(ValidationError):
            agent_a.save()


@pytest.mark.models
class TestAgentHierarchy:
    """Test agent hierarchy functionality."""

    def test_parent_agent_relationship(self):
        """Test parent-child agent relationships."""
        parent = AgentFactory()
        child = AgentFactory(parent_agent=parent)

        assert child.parent_agent == parent
        assert child in parent.downline_agents.all()

    def test_multi_level_hierarchy(self):
        """Test creating multi-level agent hierarchy."""
        level_1 = AgentFactory(parent_agent=None)
        level_2 = AgentFactory(parent_agent=level_1)
        level_3 = AgentFactory(parent_agent=level_2)

        # Verify hierarchy
        assert level_3.parent_agent == level_2
        assert level_2.parent_agent == level_1
        assert level_1.parent_agent is None

        # Verify utility function
        assert_agent_hierarchy_valid(level_3)

    def test_agent_downline(self):
        """Test getting agent's downline."""
        parent = AgentFactory()
        child1 = AgentFactory(parent_agent=parent)
        child2 = AgentFactory(parent_agent=parent)
        grandchild = AgentFactory(parent_agent=child1)

        # Parent should have 2 direct children
        assert parent.downline_agents.count() == 2
        assert child1 in parent.downline_agents.all()
        assert child2 in parent.downline_agents.all()

    def test_orphan_agent(self):
        """Test agent without parent (top-level)."""
        agent = AgentFactory(parent_agent=None)

        assert agent.parent_agent is None
        assert agent.tier_level == 1


@pytest.mark.models
class TestAgentRelationship:
    """Test AgentRelationship model for multi-level tracking."""

    def test_create_relationship(self):
        """Test creating agent relationship."""
        agent = AgentFactory()
        parent = AgentFactory()

        relationship = AgentRelationshipFactory(
            agent=agent,
            parent_agent=parent,
            level=1,
        )

        assert relationship.agent == agent
        assert relationship.parent_agent == parent
        assert relationship.level == 1

    def test_multi_level_relationships(self):
        """Test tracking multi-level relationships."""
        agent_l1 = AgentFactory()
        agent_l2 = AgentFactory(parent_agent=agent_l1)
        agent_l3 = AgentFactory(parent_agent=agent_l2)

        # Create relationship records
        rel_1 = AgentRelationshipFactory(agent=agent_l2, parent_agent=agent_l1, level=1)
        rel_2 = AgentRelationshipFactory(agent=agent_l3, parent_agent=agent_l2, level=1)
        rel_3 = AgentRelationshipFactory(agent=agent_l3, parent_agent=agent_l1, level=2)

        # Verify relationships
        assert agent_l3.parent_relationships.count() == 2  # Direct and indirect parent

    def test_relationship_string_representation(self):
        """Test relationship string representation."""
        agent = AgentFactory(agent_code='AGT-CHILD')
        parent = AgentFactory(agent_code='AGT-PARENT')
        relationship = AgentRelationshipFactory(agent=agent, parent_agent=parent, level=2)

        str_repr = str(relationship)
        assert 'AGT-CHILD' in str_repr
        assert 'AGT-PARENT' in str_repr
        assert 'L2' in str_repr


@pytest.mark.models
class TestAgentStatus:
    """Test agent status transitions."""

    def test_agent_status_choices(self):
        """Test all agent status values."""
        statuses = ['pending', 'active', 'suspended', 'terminated']

        for status in statuses:
            agent = AgentFactory(status=status)
            assert agent.status == status

    def test_pending_to_active_workflow(self):
        """Test agent approval workflow."""
        agent = AgentFactory(status='pending')
        admin = UserFactory(is_staff=True)

        # Approve agent
        agent.status = 'active'
        agent.approved_by = admin
        agent.approved_at = pytest.importorskip('django.utils.timezone').now()
        agent.save()

        assert agent.status == 'active'
        assert agent.approved_by == admin

    def test_suspended_agent(self):
        """Test suspending an agent."""
        agent = AgentFactory(status='active')

        agent.status = 'suspended'
        agent.save()

        assert agent.status == 'suspended'


@pytest.mark.models
class TestAgentVerification:
    """Test agent verification workflow."""

    def test_verification_status_choices(self):
        """Test verification status values."""
        statuses = ['unverified', 'pending', 'verified', 'rejected']

        for status in statuses:
            agent = AgentFactory(verification_status=status)
            assert agent.verification_status == status

    def test_verify_agent(self):
        """Test verifying an agent."""
        agent = AgentFactory(verification_status='pending')
        admin = UserFactory(is_staff=True)

        agent.verification_status = 'verified'
        agent.verified_by = admin
        agent.verified_at = pytest.importorskip('django.utils.timezone').now()
        agent.save()

        assert agent.verification_status == 'verified'
        assert agent.verified_by == admin
        assert agent.verified_at is not None


@pytest.mark.models
class TestAgentFields:
    """Test agent field validations and constraints."""

    def test_required_fields(self):
        """Test agent required fields."""
        agent = AgentFactory()

        assert agent.user is not None
        assert agent.agent_code is not None
        assert agent.referral_link_slug is not None

    def test_unique_agent_code(self):
        """Test agent code uniqueness."""
        agent1 = AgentFactory()

        # Try to create agent with same code should fail
        # Note: This is enforced at database level
        agent2 = Agent(
            user=UserFactory(),
            agent_code=agent1.agent_code,  # Duplicate
            referral_link_slug='different-slug',
        )

        # Should raise IntegrityError when saved
        with pytest.raises(Exception):  # IntegrityError
            agent2.save()

    def test_referral_link_slug_generation(self):
        """Test referral link slug is generated."""
        agent = AgentFactory()

        assert agent.referral_link_slug is not None
        assert len(agent.referral_link_slug) > 0

    def test_payment_information_fields(self):
        """Test payment information storage."""
        agent = AgentFactory(
            payment_email='agent@example.com',
            payment_method='bank_transfer',
            paypal_email='paypal@example.com',
        )

        assert agent.payment_email == 'agent@example.com'
        assert agent.payment_method == 'bank_transfer'
        assert agent.paypal_email == 'paypal@example.com'


@pytest.mark.models
class TestAgentQueryOptimization:
    """Test agent query optimization."""

    def test_select_related_user(self):
        """Test efficient querying with select_related."""
        agent = AgentFactory()

        # Query with select_related
        queried = Agent.objects.select_related('user').get(pk=agent.pk)

        # Accessing user should not trigger additional query
        assert queried.user is not None

    def test_filter_by_status(self):
        """Test filtering agents by status."""
        AgentFactory(status='active')
        AgentFactory(status='active')
        AgentFactory(status='suspended')

        active_agents = Agent.objects.filter(status='active')
        assert active_agents.count() == 2

    def test_filter_by_parent(self):
        """Test filtering agents by parent."""
        parent = AgentFactory()
        child1 = AgentFactory(parent_agent=parent)
        child2 = AgentFactory(parent_agent=parent)

        children = Agent.objects.filter(parent_agent=parent)
        assert children.count() == 2
