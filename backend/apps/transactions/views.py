"""
Views for transactions app
"""

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction as db_transaction
from django.db.models import Q, Count, Sum
from decimal import Decimal
from .models import Transaction
from .serializers import (
    TransactionListSerializer,
    TransactionDetailSerializer,
    TransactionCreateSerializer,
    TransactionUpdateSerializer,
    CommissionCalculationSerializer
)
from .filters import TransactionFilter


class TransactionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for transaction management.

    Endpoints:
    - list: GET /api/v1/transactions/
    - create: POST /api/v1/transactions/
    - retrieve: GET /api/v1/transactions/{id}/
    - update: PUT /api/v1/transactions/{id}/
    - partial_update: PATCH /api/v1/transactions/{id}/
    - destroy: DELETE /api/v1/transactions/{id}/
    - calculate_commissions: POST /api/v1/transactions/{id}/calculate-commissions/
    - complete: POST /api/v1/transactions/{id}/complete/
    - refund: POST /api/v1/transactions/{id}/refund/
    - stats: GET /api/v1/transactions/stats/
    """

    queryset = Transaction.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    filterset_class = TransactionFilter
    search_fields = [
        'transaction_number', 'invoice_number',
        'customer__first_name', 'customer__last_name',
        'customer__email', 'gateway_transaction_id',
        'quickbooks_transaction_id'
    ]
    ordering_fields = [
        'created_at', 'updated_at', 'completed_at', 'total_amount',
        'net_amount', 'subtotal', 'transaction_number', 'date_collected'
    ]
    ordering = ['-created_at']

    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'list':
            return TransactionListSerializer
        elif self.action == 'create':
            return TransactionCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return TransactionUpdateSerializer
        elif self.action == 'calculate_commissions':
            return CommissionCalculationSerializer
        return TransactionDetailSerializer

    def get_permissions(self):
        """Set permissions based on action"""
        if self.action in ['list', 'retrieve', 'stats']:
            return [permissions.IsAuthenticated()]
        elif self.action in ['create', 'update', 'partial_update', 'complete', 'refund']:
            return [permissions.IsAdminUser()]
        elif self.action == 'destroy':
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        """
        Optimize queryset with select_related and prefetch_related
        SECURITY: Enforce authorization - users can only see their own transactions
        """
        queryset = Transaction.objects.select_related(
            'customer', 'user', 'subscription', 'product',
            'school', 'faculty', 'referred_by_agent',
            'country', 'region_1', 'region_2'
        )

        user = self.request.user

        # Staff can see all transactions
        if user.is_staff:
            return queryset

        # Customers see only their transactions
        if hasattr(user, 'customer_profile'):
            return queryset.filter(customer=user.customer_profile)

        # Agents see transactions from their referred customers
        if hasattr(user, 'agent_profile'):
            return queryset.filter(
                Q(referred_by_agent=user.agent_profile) |
                Q(customer__referred_by_agent=user.agent_profile)
            )

        # No profile = no access to any transactions
        return queryset.none()

    @db_transaction.atomic
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def calculate_commissions(self, request, pk=None):
        """
        Calculate commissions for a transaction.
        Creates commission records based on transaction's stored commission rates.
        """
        transaction = self.get_object()

        if transaction.status != 'completed':
            return Response(
                {'detail': 'Transaction must be completed before calculating commissions.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check if commissions already exist
        if transaction.commissions.exists():
            return Response(
                {'detail': 'Commissions already calculated for this transaction.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Calculate commissions using transaction's stored rates
        commission_data = transaction.calculate_commissions()

        if not commission_data:
            return Response(
                {'detail': 'No commissions to calculate (no referral chain).'},
                status=status.HTTP_200_OK
            )

        # Create commission records
        from apps.commissions.models import Commission
        commissions_created = []

        for data in commission_data:
            commission = Commission.objects.create(
                transaction=transaction,
                agent_id=data['agent_id'],
                level=data['level'],
                commission_rate=data['rate'],
                commission_amount=data['commission_amount'],
                currency=transaction.currency,
                status='pending'
            )
            commissions_created.append(commission)

        # Calculate total
        total_commission = sum(c.commission_amount for c in commissions_created)

        from apps.commissions.serializers import CommissionListSerializer
        result = {
            'transaction_id': transaction.id,
            'commissions': CommissionListSerializer(commissions_created, many=True).data,
            'total_commission_amount': total_commission
        }

        return Response(result, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def complete(self, request, pk=None):
        """Mark transaction as completed"""
        transaction = self.get_object()

        if transaction.status == 'completed':
            return Response(
                {'detail': 'Transaction is already completed.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        from django.utils import timezone
        transaction.status = 'completed'
        transaction.completed_at = timezone.now()
        transaction.save()

        return Response(
            {
                'detail': 'Transaction marked as completed.',
                'transaction': TransactionDetailSerializer(transaction).data
            },
            status=status.HTTP_200_OK
        )

    @db_transaction.atomic
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def refund(self, request, pk=None):
        """Process transaction refund"""
        transaction = self.get_object()

        if transaction.status != 'completed':
            return Response(
                {'detail': 'Can only refund completed transactions.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        refund_amount = request.data.get('refund_amount')
        if not refund_amount:
            refund_amount = transaction.total_amount

        try:
            refund_amount = Decimal(str(refund_amount))
        except (ValueError, TypeError):
            return Response(
                {'detail': 'Invalid refund amount.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if refund_amount > transaction.total_amount:
            return Response(
                {'detail': 'Refund amount cannot exceed transaction total.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Update transaction status
        transaction.status = 'refunded'
        transaction.save()

        # Cancel any pending commissions
        transaction.commissions.filter(status='pending').update(status='cancelled')

        return Response(
            {
                'detail': f'Transaction refunded: {refund_amount} {transaction.currency}',
                'transaction': TransactionDetailSerializer(transaction).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get transaction statistics"""
        queryset = self.get_queryset()

        stats = {
            'total_transactions': queryset.count(),
            'completed_transactions': queryset.filter(status='completed').count(),
            'pending_transactions': queryset.filter(status='pending').count(),
            'failed_transactions': queryset.filter(status='failed').count(),
            'refunded_transactions': queryset.filter(status='refunded').count(),
            'total_revenue': float(
                queryset.filter(status='completed').aggregate(
                    total=Sum('total_amount')
                )['total'] or 0
            ),
            'total_net_revenue': float(
                queryset.filter(status='completed').aggregate(
                    total=Sum('net_amount')
                )['total'] or 0
            ),
            'by_type': dict(
                queryset.values('transaction_type').annotate(
                    count=Count('id')
                ).values_list('transaction_type', 'count')
            ),
            'by_payment_method': dict(
                queryset.values('payment_method').annotate(
                    count=Count('id')
                ).values_list('payment_method', 'count')
            ),
            'by_status': dict(
                queryset.values('status').annotate(
                    count=Count('id')
                ).values_list('status', 'count')
            )
        }

        return Response(stats)
