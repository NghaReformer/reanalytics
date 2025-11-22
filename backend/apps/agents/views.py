"""
Views for agents app
"""

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q, Count, Sum
from django.db import transaction as db_transaction
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes

from .models import Agent, AgentRelationship
from .serializers import (
    AgentListSerializer,
    AgentDetailSerializer,
    AgentCreateSerializer,
    AgentUpdateSerializer,
    AgentRelationshipSerializer,
    AgentDashboardSerializer
)
from .filters import AgentFilter, AgentRelationshipFilter
from apps.core.api_docs import (
    document_list_endpoint,
    document_retrieve_endpoint,
    document_create_endpoint,
    document_update_endpoint,
    document_delete_endpoint,
    document_custom_action,
    ERROR_RESPONSES,
    SEARCH_PARAMETER,
    ORDERING_PARAMETER,
    status_parameter,
)


@extend_schema_view(
    list=extend_schema(
        summary='List all agents',
        description='''
        Retrieve a paginated list of agents with filtering options.

        **Filters:**
        - `status`: Filter by agent status (active, suspended, pending, terminated)
        - `verification_status`: Filter by verification status (pending, verified, rejected)
        - `tier_level`: Filter by tier level (bronze, silver, gold, platinum, diamond)
        - `parent_agent`: Filter by parent agent ID

        **Search:** Search across agent_code, email, first_name, last_name, phone, referral_link_slug
        ''',
        tags=['Agents'],
        parameters=[
            SEARCH_PARAMETER,
            ORDERING_PARAMETER,
            OpenApiParameter('status', type=str, enum=['active', 'suspended', 'pending', 'terminated']),
            OpenApiParameter('verification_status', type=str, enum=['pending', 'verified', 'rejected']),
            OpenApiParameter('tier_level', type=str, enum=['bronze', 'silver', 'gold', 'platinum', 'diamond']),
            OpenApiParameter('parent_agent', type=OpenApiTypes.UUID, description='Filter by parent agent ID'),
        ],
        responses={200: AgentListSerializer(many=True), **ERROR_RESPONSES}
    ),
    create=extend_schema(
        summary='Create new agent',
        description='Register a new agent with referral tracking.',
        tags=['Agents'],
        request=AgentCreateSerializer,
        responses={201: AgentDetailSerializer, **ERROR_RESPONSES}
    ),
    retrieve=extend_schema(
        summary='Get agent details',
        description='Retrieve detailed information about a specific agent including relationships and statistics.',
        tags=['Agents'],
        responses={200: AgentDetailSerializer, **ERROR_RESPONSES}
    ),
    update=extend_schema(
        summary='Update agent (full)',
        description='Update all fields of an agent profile.',
        tags=['Agents'],
        request=AgentUpdateSerializer,
        responses={200: AgentDetailSerializer, **ERROR_RESPONSES}
    ),
    partial_update=extend_schema(
        summary='Update agent (partial)',
        description='Update specific fields of an agent profile.',
        tags=['Agents'],
        request=AgentUpdateSerializer,
        responses={200: AgentDetailSerializer, **ERROR_RESPONSES}
    ),
    destroy=extend_schema(
        summary='Delete agent',
        description='Permanently delete an agent. **Admin only.**',
        tags=['Agents'],
        responses={204: None, **ERROR_RESPONSES}
    ),
)
class AgentViewSet(viewsets.ModelViewSet):
    """
    ViewSet for agent management.

    Endpoints:
    - list: GET /api/v1/agents/
    - create: POST /api/v1/agents/
    - retrieve: GET /api/v1/agents/{id}/
    - update: PUT /api/v1/agents/{id}/
    - partial_update: PATCH /api/v1/agents/{id}/
    - destroy: DELETE /api/v1/agents/{id}/
    - me: GET /api/v1/agents/me/
    - dashboard: GET /api/v1/agents/dashboard/
    - verify: POST /api/v1/agents/{id}/verify/
    - approve: POST /api/v1/agents/{id}/approve/
    - reject: POST /api/v1/agents/{id}/reject/
    - suspend: POST /api/v1/agents/{id}/suspend/
    - activate: POST /api/v1/agents/{id}/activate/
    - generate_referral_link: GET /api/v1/agents/{id}/generate-referral-link/
    - downline: GET /api/v1/agents/{id}/downline/
    - upline: GET /api/v1/agents/{id}/upline/
    """

    queryset = Agent.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    filterset_class = AgentFilter
    search_fields = ['agent_code', 'email', 'first_name', 'last_name', 'phone', 'referral_link_slug']
    ordering_fields = ['created_at', 'updated_at', 'agent_code', 'tier_level', 'verified_at', 'approved_at']
    ordering = ['-created_at']

    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'list':
            return AgentListSerializer
        elif self.action == 'create':
            return AgentCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return AgentUpdateSerializer
        elif self.action == 'dashboard':
            return AgentDashboardSerializer
        return AgentDetailSerializer

    def get_permissions(self):
        """Set permissions based on action"""
        if self.action in ['list', 'retrieve', 'me', 'dashboard']:
            return [permissions.IsAuthenticated()]
        elif self.action in ['verify', 'approve', 'reject', 'suspend', 'activate', 'destroy']:
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        """
        Optimize queryset with select_related and prefetch_related
        PERFORMANCE: Prevents N+1 queries by preloading related objects
        """
        return Agent.objects.select_related(
            'user',
            'parent_agent', 'parent_agent__user',
            'verified_by', 'approved_by',
            'country', 'region'
        ).prefetch_related(
            'parent_relationships', 'parent_relationships__parent_agent',
            'child_relationships', 'child_relationships__agent',
            'downline_agents', 'downline_agents__user',
            'referred_customers', 'referred_customers__user',
            'earned_commissions', 'commission_configs'
        )

    @extend_schema(
        summary='Get current agent profile',
        description='Retrieve the agent profile of the currently authenticated user.',
        tags=['Agents'],
        responses={200: AgentDetailSerializer, **ERROR_RESPONSES}
    )
    @action(detail=False, methods=['get'])
    def me(self, request):
        """Get current user's agent profile"""
        try:
            agent = request.user.agent_profile
            serializer = AgentDetailSerializer(agent)
            return Response(serializer.data)
        except Agent.DoesNotExist:
            return Response(
                {'detail': 'You are not registered as an agent.'},
                status=status.HTTP_404_NOT_FOUND
            )

    @extend_schema(
        summary='Get agent dashboard',
        description='''
        Retrieve comprehensive dashboard data for the current agent including:

        **Statistics:**
        - Total and active customers
        - Total transactions and revenue
        - Commission earnings (total, paid, pending)
        - Downline agents count

        **Recent Activity:**
        - Last 5 customers
        - Last 5 transactions
        - Last 5 commissions
        - Downline agent relationships
        ''',
        tags=['Agents'],
        responses={200: AgentDashboardSerializer, **ERROR_RESPONSES}
    )
    @action(detail=False, methods=['get'])
    def dashboard(self, request):
        """Get agent dashboard data"""
        try:
            agent = request.user.agent_profile
        except Agent.DoesNotExist:
            return Response(
                {'detail': 'You are not registered as an agent.'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Get statistics
        from apps.customers.models import Customer
        from apps.transactions.models import Transaction
        from apps.commissions.models import Commission
        from apps.customers.serializers import CustomerListSerializer
        from apps.transactions.serializers import TransactionListSerializer
        from apps.commissions.serializers import CommissionListSerializer

        # OPTIMIZATION: Optimized querysets to prevent N+1 queries
        # Customer stats - no joins needed for stats
        customers = Customer.objects.filter(referred_by_agent=agent)
        total_customers = customers.count()
        active_customers = customers.filter(is_active=True).count()

        # Transaction stats - no joins needed for aggregations
        transactions = Transaction.objects.filter(referred_by_agent=agent)
        total_transactions = transactions.count()
        total_revenue = transactions.filter(
            status='completed'
        ).aggregate(total=Sum('total_amount'))['total'] or 0

        # Commission stats - no joins needed for aggregations
        commissions = Commission.objects.filter(agent=agent)
        total_commissions_earned = commissions.aggregate(
            total=Sum('commission_amount')
        )['total'] or 0
        total_commissions_paid = commissions.filter(
            status='paid'
        ).aggregate(total=Sum('commission_amount'))['total'] or 0
        pending_commissions = commissions.filter(
            status='pending'
        ).aggregate(total=Sum('commission_amount'))['total'] or 0

        # Downline agents - already optimized with select_related
        downline = AgentRelationship.objects.filter(
            parent_agent=agent
        ).select_related('agent__user')

        stats = {
            'total_customers': total_customers,
            'active_customers': active_customers,
            'total_transactions': total_transactions,
            'total_revenue': float(total_revenue),
            'total_commissions_earned': float(total_commissions_earned),
            'total_commissions_paid': float(total_commissions_paid),
            'pending_commissions': float(pending_commissions),
            'commission_balance': float(total_commissions_earned - total_commissions_paid),
            'total_downline_agents': downline.count()
        }

        # OPTIMIZATION: Optimize recent data queries with select_related/prefetch_related
        # Expected: 3 queries instead of N+1 for each serialized item
        recent_customers = customers.select_related('user', 'referred_by_agent').order_by('-created_at')[:5]
        recent_transactions = transactions.select_related(
            'customer', 'user', 'product', 'referred_by_agent'
        ).order_by('-created_at')[:5]
        recent_commissions = commissions.select_related(
            'transaction', 'agent__user', 'payment', 'approved_by'
        ).order_by('-created_at')[:5]

        dashboard_data = {
            'agent': AgentDetailSerializer(agent).data,
            'stats': stats,
            'recent_customers': CustomerListSerializer(recent_customers, many=True).data,
            'recent_transactions': TransactionListSerializer(recent_transactions, many=True).data,
            'recent_commissions': CommissionListSerializer(recent_commissions, many=True).data,
            'downline_agents': AgentRelationshipSerializer(downline, many=True).data
        }

        return Response(dashboard_data)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def verify(self, request, pk=None):
        """Verify agent (admin only)"""
        agent = self.get_object()

        from django.utils import timezone
        agent.verification_status = 'verified'
        agent.verified_by = request.user
        agent.verified_at = timezone.now()
        agent.save()

        return Response(
            {
                'detail': 'Agent verified successfully.',
                'agent': AgentDetailSerializer(agent).data
            },
            status=status.HTTP_200_OK
        )

    @extend_schema(
        summary='Approve agent',
        description='Approve an agent application and set status to active. **Admin only.**',
        tags=['Agents'],
        responses={
            200: AgentDetailSerializer,
            **ERROR_RESPONSES
        }
    )
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def approve(self, request, pk=None):
        """Approve agent (admin only)"""
        agent = self.get_object()

        from django.utils import timezone
        agent.status = 'active'
        agent.approved_by = request.user
        agent.approved_at = timezone.now()
        agent.save()

        return Response(
            {
                'detail': 'Agent approved successfully.',
                'agent': AgentDetailSerializer(agent).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def reject(self, request, pk=None):
        """Reject agent (admin only)"""
        agent = self.get_object()
        reason = request.data.get('reason', '')

        agent.status = 'terminated'
        agent.verification_status = 'rejected'
        agent.rejection_reason = reason
        agent.save()

        return Response(
            {
                'detail': 'Agent rejected.',
                'agent': AgentDetailSerializer(agent).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def suspend(self, request, pk=None):
        """Suspend agent (admin only)"""
        agent = self.get_object()
        reason = request.data.get('reason', '')

        agent.status = 'suspended'
        if reason:
            agent.metadata['suspension_reason'] = reason
        agent.save()

        return Response(
            {
                'detail': 'Agent suspended.',
                'agent': AgentDetailSerializer(agent).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def activate(self, request, pk=None):
        """Activate agent (admin only)"""
        agent = self.get_object()

        agent.status = 'active'
        agent.save()

        return Response(
            {
                'detail': 'Agent activated.',
                'agent': AgentDetailSerializer(agent).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['get'])
    def generate_referral_link(self, request, pk=None):
        """Generate referral link for agent"""
        agent = self.get_object()

        # Verify user has access to this agent
        if agent.user != request.user and not request.user.is_staff:
            return Response(
                {'detail': 'You can only generate referral links for your own agent account.'},
                status=status.HTTP_403_FORBIDDEN
            )

        from django.conf import settings
        base_url = request.build_absolute_uri('/')[:-1]
        referral_link = f"{base_url}/ref/{agent.referral_link_slug}"

        return Response({
            'referral_link': referral_link,
            'referral_slug': agent.referral_link_slug,
            'agent_code': agent.agent_code
        })

    @action(detail=True, methods=['get'])
    def downline(self, request, pk=None):
        """Get agent's downline (agents they referred)"""
        agent = self.get_object()

        # Verify user has access
        if agent.user != request.user and not request.user.is_staff:
            return Response(
                {'detail': 'You can only view your own downline.'},
                status=status.HTTP_403_FORBIDDEN
            )

        downline = AgentRelationship.objects.filter(
            parent_agent=agent
        ).select_related('agent__user').order_by('level', 'established_at')

        serializer = AgentRelationshipSerializer(downline, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def upline(self, request, pk=None):
        """Get agent's upline (agents above them)"""
        agent = self.get_object()

        # Verify user has access
        if agent.user != request.user and not request.user.is_staff:
            return Response(
                {'detail': 'You can only view your own upline.'},
                status=status.HTTP_403_FORBIDDEN
            )

        upline = AgentRelationship.objects.filter(
            agent=agent
        ).select_related('parent_agent__user').order_by('level')

        serializer = AgentRelationshipSerializer(upline, many=True)
        return Response(serializer.data)


class AgentRelationshipViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Read-only ViewSet for agent relationships.

    Endpoints:
    - list: GET /api/v1/agent-relationships/
    - retrieve: GET /api/v1/agent-relationships/{id}/
    """

    queryset = AgentRelationship.objects.select_related(
        'agent__user', 'parent_agent__user'
    ).all()
    serializer_class = AgentRelationshipSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['agent', 'parent_agent', 'level']
    ordering_fields = ['established_at', 'level']
    ordering = ['level', 'established_at']
