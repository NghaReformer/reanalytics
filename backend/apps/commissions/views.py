"""
Views for commissions app

All commission operations now use the services layer for proper
transaction handling and race condition protection.
"""

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction as db_transaction
from django.db.models import Q, Sum, Count
from decimal import Decimal
import logging

from .models import (
    CommissionConfigGlobal,
    CommissionConfigAgent,
    Commission,
    CommissionPayment
)
from .serializers import (
    CommissionConfigGlobalSerializer,
    CommissionConfigAgentSerializer,
    CommissionListSerializer,
    CommissionDetailSerializer,
    CommissionPaymentListSerializer,
    CommissionPaymentDetailSerializer,
    CommissionPaymentCreateSerializer,
    CommissionEarningsSerializer
)
from .filters import (
    CommissionFilter,
    CommissionPaymentFilter,
    CommissionConfigGlobalFilter,
    CommissionConfigAgentFilter
)
from . import services

logger = logging.getLogger(__name__)


class CommissionConfigGlobalViewSet(viewsets.ModelViewSet):
    """
    ViewSet for global commission configuration.

    Endpoints:
    - list: GET /api/v1/commission-config-global/
    - create: POST /api/v1/commission-config-global/
    - retrieve: GET /api/v1/commission-config-global/{id}/
    - update: PUT /api/v1/commission-config-global/{id}/
    - partial_update: PATCH /api/v1/commission-config-global/{id}/
    - destroy: DELETE /api/v1/commission-config-global/{id}/
    - current: GET /api/v1/commission-config-global/current/
    """

    queryset = CommissionConfigGlobal.objects.all()
    serializer_class = CommissionConfigGlobalSerializer
    permission_classes = [permissions.IsAdminUser]
    filterset_class = CommissionConfigGlobalFilter
    search_fields = []
    ordering_fields = ['level', 'effective_from', 'created_at', 'updated_at', 'commission_value']
    ordering = ['level', '-effective_from']

    @action(detail=False, methods=['get'])
    def current(self, request):
        """Get current global commission configuration"""
        current_configs = CommissionConfigGlobal.objects.filter(
            is_current=True
        ).order_by('level')

        serializer = self.get_serializer(current_configs, many=True)
        return Response(serializer.data)


class CommissionConfigAgentViewSet(viewsets.ModelViewSet):
    """
    ViewSet for agent-specific commission configuration.

    Endpoints:
    - list: GET /api/v1/commission-config-agent/
    - create: POST /api/v1/commission-config-agent/
    - retrieve: GET /api/v1/commission-config-agent/{id}/
    - update: PUT /api/v1/commission-config-agent/{id}/
    - partial_update: PATCH /api/v1/commission-config-agent/{id}/
    - destroy: DELETE /api/v1/commission-config-agent/{id}/
    - by_agent: GET /api/v1/commission-config-agent/by-agent/{agent_id}/
    """

    queryset = CommissionConfigAgent.objects.all()
    serializer_class = CommissionConfigAgentSerializer
    permission_classes = [permissions.IsAdminUser]
    filterset_class = CommissionConfigAgentFilter
    search_fields = []
    ordering_fields = ['level', 'effective_from', 'created_at', 'updated_at', 'commission_value']
    ordering = ['agent', 'level', '-effective_from']

    @action(detail=False, methods=['get'], url_path='by-agent/(?P<agent_id>[^/.]+)')
    def by_agent(self, request, agent_id=None):
        """Get commission configuration for specific agent"""
        configs = CommissionConfigAgent.objects.filter(
            agent_id=agent_id,
            is_current=True
        ).order_by('level')

        serializer = self.get_serializer(configs, many=True)
        return Response(serializer.data)


class CommissionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for commission management.

    Endpoints:
    - list: GET /api/v1/commissions/
    - retrieve: GET /api/v1/commissions/{id}/
    - update: PATCH /api/v1/commissions/{id}/
    - approve: POST /api/v1/commissions/{id}/approve/
    - approve_batch: POST /api/v1/commissions/approve-batch/
    - my_earnings: GET /api/v1/commissions/my-earnings/
    - stats: GET /api/v1/commissions/stats/
    """

    queryset = Commission.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    filterset_class = CommissionFilter
    search_fields = [
        'transaction__transaction_number',
        'agent__agent_code',
        'agent__user__email'
    ]
    ordering_fields = ['created_at', 'updated_at', 'commission_amount', 'level', 'paid_at', 'approved_at']
    ordering = ['-created_at']

    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'list':
            return CommissionListSerializer
        elif self.action == 'my_earnings':
            return CommissionEarningsSerializer
        return CommissionDetailSerializer

    def get_permissions(self):
        """Set permissions based on action"""
        if self.action in ['list', 'retrieve', 'my_earnings']:
            return [permissions.IsAuthenticated()]
        elif self.action in ['update', 'approve', 'approve_batch']:
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        """Optimize queryset and filter for agents"""
        queryset = Commission.objects.select_related(
            'transaction', 'agent__user', 'payment', 'approved_by'
        )

        # If user is an agent, filter to their commissions
        if hasattr(self.request.user, 'agent_profile') and not self.request.user.is_staff:
            agent = self.request.user.agent_profile
            queryset = queryset.filter(agent=agent)

        return queryset

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def approve(self, request, pk=None):
        """
        Approve a commission (admin only).

        Uses services layer for proper locking and transaction handling.
        """
        try:
            notes = request.data.get('notes', '')
            commission = services.approve_commission(
                commission_id=str(pk),
                approved_by_user=request.user,
                notes=notes
            )

            return Response(
                {
                    'detail': 'Commission approved successfully.',
                    'commission': CommissionDetailSerializer(commission).data
                },
                status=status.HTTP_200_OK
            )

        except services.CommissionValidationError as e:
            return Response(
                {'detail': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except services.CommissionError as e:
            logger.error(f"Error approving commission {pk}: {e}")
            return Response(
                {'detail': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        except Exception as e:
            logger.exception(f"Unexpected error approving commission {pk}: {e}")
            return Response(
                {'detail': 'An unexpected error occurred.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def approve_batch(self, request):
        """
        Approve multiple commissions in a batch (admin only).

        Uses services layer with proper locking to prevent race conditions.
        All approvals are done in a single atomic transaction.
        """
        commission_ids = request.data.get('commission_ids', [])
        notes = request.data.get('notes', '')

        if not commission_ids:
            return Response(
                {'detail': 'commission_ids is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            result = services.approve_commissions_batch(
                commission_ids=commission_ids,
                approved_by_user=request.user,
                notes=notes
            )

            return Response(
                {
                    'detail': f"Approved {result['approved_count']} commissions.",
                    'approved_count': result['approved_count'],
                    'failed_count': result['failed_count'],
                    'approved_ids': result['approved_ids'],
                    'errors': result['errors']
                },
                status=status.HTTP_200_OK
            )

        except services.CommissionValidationError as e:
            return Response(
                {'detail': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except services.CommissionError as e:
            logger.error(f"Error in batch approval: {e}")
            return Response(
                {'detail': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        except Exception as e:
            logger.exception(f"Unexpected error in batch approval: {e}")
            return Response(
                {'detail': 'An unexpected error occurred.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    def my_earnings(self, request):
        """Get earnings summary for authenticated agent"""
        if not hasattr(request.user, 'agent_profile'):
            return Response(
                {'detail': 'You are not registered as an agent.'},
                status=status.HTTP_403_FORBIDDEN
            )

        agent = request.user.agent_profile
        commissions = Commission.objects.filter(agent=agent)

        # Calculate totals
        total_earned = commissions.aggregate(
            total=Sum('commission_amount')
        )['total'] or Decimal('0.00')

        total_paid = commissions.filter(status='paid').aggregate(
            total=Sum('commission_amount')
        )['total'] or Decimal('0.00')

        total_pending = commissions.filter(status='pending').aggregate(
            total=Sum('commission_amount')
        )['total'] or Decimal('0.00')

        balance = total_earned - total_paid

        # By status
        by_status = {}
        for status_choice, _ in Commission._meta.get_field('status').choices:
            count = commissions.filter(status=status_choice).count()
            if count > 0:
                by_status[status_choice] = count

        # By level
        by_level = {}
        for level in [1, 2, 3, 4, 5]:
            amount = commissions.filter(level=level).aggregate(
                total=Sum('commission_amount')
            )['total']
            if amount:
                by_level[level] = float(amount)

        earnings_data = {
            'agent_id': agent.id,
            'total_earned': float(total_earned),
            'total_paid': float(total_paid),
            'total_pending': float(total_pending),
            'balance': float(balance),
            'by_status': by_status,
            'by_level': by_level
        }

        return Response(earnings_data)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAdminUser])
    def stats(self, request):
        """Get commission statistics (admin only)"""
        queryset = self.get_queryset()

        stats = {
            'total_commissions': queryset.count(),
            'pending_commissions': queryset.filter(status='pending').count(),
            'approved_commissions': queryset.filter(status='approved').count(),
            'paid_commissions': queryset.filter(status='paid').count(),
            'cancelled_commissions': queryset.filter(status='cancelled').count(),
            'total_commission_amount': float(
                queryset.aggregate(total=Sum('commission_amount'))['total'] or 0
            ),
            'total_paid_amount': float(
                queryset.filter(status='paid').aggregate(
                    total=Sum('commission_amount')
                )['total'] or 0
            ),
            'total_pending_amount': float(
                queryset.filter(status='pending').aggregate(
                    total=Sum('commission_amount')
                )['total'] or 0
            ),
            'by_level': {}
        }

        # By level
        for level in [1, 2, 3, 4, 5]:
            count = queryset.filter(level=level).count()
            amount = queryset.filter(level=level).aggregate(
                total=Sum('commission_amount')
            )['total']
            if count > 0:
                stats['by_level'][level] = {
                    'count': count,
                    'amount': float(amount or 0)
                }

        return Response(stats)


class CommissionPaymentViewSet(viewsets.ModelViewSet):
    """
    ViewSet for commission payment management.

    Endpoints:
    - list: GET /api/v1/commission-payments/
    - create: POST /api/v1/commission-payments/
    - retrieve: GET /api/v1/commission-payments/{id}/
    - update: PATCH /api/v1/commission-payments/{id}/
    - complete: POST /api/v1/commission-payments/{id}/complete/
    - by_agent: GET /api/v1/commission-payments/by-agent/
    """

    queryset = CommissionPayment.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    filterset_class = CommissionPaymentFilter
    search_fields = ['payment_number', 'agent__agent_code', 'gateway_transaction_id', 'bank_name']
    ordering_fields = ['created_at', 'updated_at', 'total_amount', 'completed_at', 'processed_at']
    ordering = ['-created_at']

    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'list':
            return CommissionPaymentListSerializer
        elif self.action == 'create':
            return CommissionPaymentCreateSerializer
        return CommissionPaymentDetailSerializer

    def get_permissions(self):
        """Set permissions based on action"""
        if self.action in ['list', 'retrieve', 'by_agent']:
            return [permissions.IsAuthenticated()]
        elif self.action in ['create', 'update', 'complete', 'destroy']:
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        """Optimize queryset and filter for agents"""
        queryset = CommissionPayment.objects.select_related(
            'agent__user', 'processed_by'
        ).prefetch_related('commissions')

        # If user is an agent, filter to their payments
        if hasattr(self.request.user, 'agent_profile') and not self.request.user.is_staff:
            agent = self.request.user.agent_profile
            queryset = queryset.filter(agent=agent)

        return queryset

    @action(detail=False, methods=['get'])
    def by_agent(self, request):
        """Get payments for authenticated agent"""
        if not hasattr(request.user, 'agent_profile'):
            return Response(
                {'detail': 'You are not registered as an agent.'},
                status=status.HTTP_403_FORBIDDEN
            )

        agent = request.user.agent_profile
        payments = self.get_queryset().filter(agent=agent)

        # Apply pagination
        page = self.paginate_queryset(payments)
        if page is not None:
            serializer = CommissionPaymentListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = CommissionPaymentListSerializer(payments, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def complete(self, request, pk=None):
        """
        Mark payment as completed (admin only).

        Uses services layer for proper locking and transaction handling.
        """
        try:
            gateway_transaction_id = request.data.get('gateway_transaction_id', '')
            notes = request.data.get('notes', '')

            payment = services.complete_commission_payment(
                payment_id=str(pk),
                completed_by_user=request.user,
                gateway_transaction_id=gateway_transaction_id,
                notes=notes
            )

            return Response(
                {
                    'detail': 'Payment completed successfully.',
                    'payment': CommissionPaymentDetailSerializer(payment).data
                },
                status=status.HTTP_200_OK
            )

        except services.CommissionValidationError as e:
            return Response(
                {'detail': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except services.CommissionError as e:
            logger.error(f"Error completing payment {pk}: {e}")
            return Response(
                {'detail': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        except Exception as e:
            logger.exception(f"Unexpected error completing payment {pk}: {e}")
            return Response(
                {'detail': 'An unexpected error occurred.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
