"""
Subscription ViewSet with full CRUD and custom actions
Comprehensive API for subscription management
"""

import logging
from datetime import timedelta

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.db import transaction
from django.db.models import Q, Count, Sum
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiResponse
from drf_spectacular.types import OpenApiTypes

from .models import Subscription, SubscriptionEvent
from .serializers import (
    SubscriptionListSerializer,
    SubscriptionDetailSerializer,
    SubscriptionCreateSerializer,
    SubscriptionUpdateSerializer,
    SubscriptionEventSerializer,
    SubscriptionCancelSerializer,
    SubscriptionUpgradeDowngradeSerializer,
    SubscriptionActionSerializer
)
from .services import (
    cancel_subscription,
    pause_subscription,
    resume_subscription,
    upgrade_subscription,
    downgrade_subscription,
    process_subscription_renewal,
    retry_subscription_payment,
    create_subscription_event
)

logger = logging.getLogger(__name__)


class SubscriptionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing subscriptions with full CRUD and custom actions.

    Custom Actions:
    - cancel: Cancel subscription (immediate or at period end)
    - pause: Pause active subscription
    - resume: Resume paused subscription
    - upgrade: Upgrade to higher tier product
    - downgrade: Downgrade to lower tier product
    - renew: Manually trigger renewal
    - retry_payment: Retry failed payment
    - events: Get subscription event history
    - statistics: Get subscription statistics
    """

    # OPTIMIZATION: Comprehensive query optimization to prevent N+1 queries
    # Expected: 1-2 queries for listing subscriptions instead of N+1
    queryset = Subscription.objects.select_related(
        'customer', 'customer__user',
        'user',
        'product',
        'product_price',
        'referred_by_agent', 'referred_by_agent__user',
        'cancelled_by',
        'created_by',
        'updated_by'
    ).prefetch_related('transactions', 'events')
    permission_classes = [IsAuthenticated]
    filterset_fields = ['status', 'billing_period', 'auto_renewal_enabled', 'is_trial_active']
    search_fields = [
        'subscription_number', 'customer__email', 'customer__first_name',
        'customer__last_name', 'product__name'
    ]
    ordering_fields = ['created_at', 'start_date', 'next_billing_date', 'amount']
    ordering = ['-created_at']

    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'list':
            return SubscriptionListSerializer
        elif self.action == 'create':
            return SubscriptionCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return SubscriptionUpdateSerializer
        elif self.action == 'cancel':
            return SubscriptionCancelSerializer
        elif self.action in ['upgrade', 'downgrade']:
            return SubscriptionUpgradeDowngradeSerializer
        elif self.action == 'events':
            return SubscriptionEventSerializer
        return SubscriptionDetailSerializer

    def get_queryset(self):
        """Filter subscriptions based on user role and query parameters"""
        user = self.request.user
        queryset = self.queryset

        # Role-based filtering
        if user.has_role('customer') and not user.is_staff:
            # Customers see only their own subscriptions
            queryset = queryset.filter(
                Q(customer__user=user) | Q(user=user)
            )
        elif user.has_role('agent') and not user.is_staff:
            # Agents see subscriptions they referred
            queryset = queryset.filter(referred_by_agent__user=user)
        # Staff/admin see all subscriptions

        # Query parameter filters
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        expiring_soon = self.request.query_params.get('expiring_soon')
        if expiring_soon == 'true':
            seven_days = timezone.now() + timedelta(days=7)
            queryset = queryset.filter(
                next_billing_date__lte=seven_days,
                status='active'
            )

        past_due = self.request.query_params.get('past_due')
        if past_due == 'true':
            queryset = queryset.filter(
                Q(status='past_due') | Q(failed_payment_count__gt=0)
            )

        customer_id = self.request.query_params.get('customer')
        if customer_id:
            queryset = queryset.filter(customer_id=customer_id)

        product_id = self.request.query_params.get('product')
        if product_id:
            queryset = queryset.filter(product_id=product_id)

        return queryset

    def perform_create(self, serializer):
        """Create subscription with user tracking"""
        subscription = serializer.save(
            created_by=self.request.user,
            updated_by=self.request.user
        )
        logger.info(
            f"Subscription {subscription.subscription_number} created by {self.request.user.email}"
        )

    def perform_update(self, serializer):
        """Update subscription with user tracking"""
        subscription = serializer.save(updated_by=self.request.user)
        logger.info(
            f"Subscription {subscription.subscription_number} updated by {self.request.user.email}"
        )

    @extend_schema(
        summary="Cancel subscription",
        description="Cancel an active or paused subscription. Can be immediate or at end of billing period.",
        request=SubscriptionCancelSerializer,
        responses={
            200: OpenApiResponse(description="Subscription cancelled successfully"),
            400: OpenApiResponse(description="Invalid request or subscription cannot be cancelled"),
            404: OpenApiResponse(description="Subscription not found")
        }
    )
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel subscription"""
        subscription = self.get_object()
        serializer = SubscriptionCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        reason = serializer.validated_data.get('reason', '')
        immediate = serializer.validated_data.get('immediate', False)

        result = cancel_subscription(
            subscription=subscription,
            reason=reason,
            immediate=immediate,
            user=request.user
        )

        if result['success']:
            return Response({
                'status': 'success',
                'message': result['message'],
                'end_date': result.get('end_date')
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'status': 'error',
                'message': result['error']
            }, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Pause subscription",
        description="Pause an active subscription. Billing will be suspended.",
        request=SubscriptionActionSerializer,
        responses={
            200: OpenApiResponse(description="Subscription paused successfully"),
            400: OpenApiResponse(description="Only active subscriptions can be paused")
        }
    )
    @action(detail=True, methods=['post'])
    def pause(self, request, pk=None):
        """Pause subscription"""
        subscription = self.get_object()

        result = pause_subscription(
            subscription=subscription,
            user=request.user
        )

        if result['success']:
            return Response({
                'status': 'success',
                'message': result['message']
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'status': 'error',
                'message': result['error']
            }, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Resume subscription",
        description="Resume a paused subscription. Billing will continue.",
        request=SubscriptionActionSerializer,
        responses={
            200: OpenApiResponse(description="Subscription resumed successfully"),
            400: OpenApiResponse(description="Only paused subscriptions can be resumed")
        }
    )
    @action(detail=True, methods=['post'])
    def resume(self, request, pk=None):
        """Resume paused subscription"""
        subscription = self.get_object()

        result = resume_subscription(
            subscription=subscription,
            user=request.user
        )

        if result['success']:
            return Response({
                'status': 'success',
                'message': result['message']
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'status': 'error',
                'message': result['error']
            }, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Upgrade subscription",
        description="Upgrade subscription to a higher tier product. New product must be more expensive.",
        request=SubscriptionUpgradeDowngradeSerializer,
        responses={
            200: OpenApiResponse(description="Subscription upgraded successfully"),
            400: OpenApiResponse(description="Invalid upgrade or product not found")
        }
    )
    @action(detail=True, methods=['post'])
    def upgrade(self, request, pk=None):
        """Upgrade subscription to higher tier"""
        subscription = self.get_object()
        serializer = SubscriptionUpgradeDowngradeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product_id = serializer.validated_data['product_id']

        # Get new product
        from apps.products.models import Product
        try:
            new_product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Product not found'
            }, status=status.HTTP_404_NOT_FOUND)

        result = upgrade_subscription(
            subscription=subscription,
            new_product=new_product,
            user=request.user
        )

        if result['success']:
            return Response({
                'status': 'success',
                'message': result['message'],
                'new_price': result['new_price']
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'status': 'error',
                'message': result['error']
            }, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Downgrade subscription",
        description="Downgrade subscription to a lower tier product. New product must be less expensive.",
        request=SubscriptionUpgradeDowngradeSerializer,
        responses={
            200: OpenApiResponse(description="Subscription downgraded successfully"),
            400: OpenApiResponse(description="Invalid downgrade or product not found")
        }
    )
    @action(detail=True, methods=['post'])
    def downgrade(self, request, pk=None):
        """Downgrade subscription to lower tier"""
        subscription = self.get_object()
        serializer = SubscriptionUpgradeDowngradeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product_id = serializer.validated_data['product_id']

        # Get new product
        from apps.products.models import Product
        try:
            new_product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Product not found'
            }, status=status.HTTP_404_NOT_FOUND)

        result = downgrade_subscription(
            subscription=subscription,
            new_product=new_product,
            user=request.user
        )

        if result['success']:
            return Response({
                'status': 'success',
                'message': result['message'],
                'new_price': result['new_price']
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'status': 'error',
                'message': result['error']
            }, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Renew subscription",
        description="Manually trigger subscription renewal. Creates a new billing transaction.",
        responses={
            200: OpenApiResponse(description="Renewal queued successfully"),
            400: OpenApiResponse(description="Subscription cannot be renewed")
        }
    )
    @action(detail=True, methods=['post'])
    def renew(self, request, pk=None):
        """Manually renew subscription"""
        subscription = self.get_object()

        result = process_subscription_renewal(subscription)

        if result['success']:
            return Response({
                'status': 'success',
                'message': result.get('message', 'Renewal queued successfully'),
                'task_id': result.get('task_id')
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'status': 'error',
                'message': result['error']
            }, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Retry failed payment",
        description="Retry payment for a subscription with failed payments.",
        responses={
            200: OpenApiResponse(description="Payment retry queued successfully"),
            400: OpenApiResponse(description="No failed payments or retry not possible")
        }
    )
    @action(detail=True, methods=['post'])
    def retry_payment(self, request, pk=None):
        """Retry failed payment for subscription"""
        subscription = self.get_object()

        result = retry_subscription_payment(subscription)

        if result['success']:
            return Response({
                'status': 'success',
                'message': result['message'],
                'task_id': result.get('task_id')
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'status': 'error',
                'message': result['error']
            }, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Get subscription events",
        description="Get event history for a subscription including all lifecycle changes.",
        responses={
            200: OpenApiResponse(
                response=SubscriptionEventSerializer(many=True),
                description="List of subscription events"
            )
        }
    )
    @action(detail=True, methods=['get'])
    def events(self, request, pk=None):
        """Get subscription event history"""
        subscription = self.get_object()

        # OPTIMIZATION: select_related for created_by and transaction to prevent N+1
        # Expected: 1 query instead of N+1 for event serialization
        events = subscription.events.select_related('created_by', 'transaction').order_by('-created_at')

        # Pagination
        page = self.paginate_queryset(events)
        if page is not None:
            serializer = SubscriptionEventSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = SubscriptionEventSerializer(events, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Get subscription statistics",
        description="Get detailed statistics for a subscription including payments, renewals, and usage.",
        responses={
            200: OpenApiResponse(description="Subscription statistics")
        }
    )
    @action(detail=True, methods=['get'])
    def statistics(self, request, pk=None):
        """Get subscription statistics"""
        subscription = self.get_object()

        # Calculate statistics
        from decimal import Decimal

        completed_transactions = subscription.transactions.filter(status='completed')
        total_paid = completed_transactions.aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
        failed_transactions = subscription.transactions.filter(status='failed')

        stats = {
            'subscription': {
                'id': str(subscription.id),
                'subscription_number': subscription.subscription_number,
                'status': subscription.status,
                'created_at': subscription.created_at.isoformat()
            },
            'financial': {
                'total_paid': str(total_paid),
                'current_amount': str(subscription.amount),
                'currency': subscription.currency,
                'outstanding_balance': str(subscription.outstanding_balance),
                'setup_fee': str(subscription.setup_fee)
            },
            'transactions': {
                'total_count': subscription.transactions.count(),
                'completed_count': completed_transactions.count(),
                'failed_count': failed_transactions.count(),
                'pending_count': subscription.transactions.filter(status='pending').count(),
                'average_amount': str(total_paid / completed_transactions.count()) if completed_transactions.count() > 0 else '0.00'
            },
            'renewals': {
                'renewal_count': subscription.renewal_count,
                'next_billing_date': subscription.next_billing_date.isoformat() if subscription.next_billing_date else None,
                'days_until_renewal': (subscription.next_billing_date - timezone.now()).days if subscription.next_billing_date else None,
                'auto_renewal_enabled': subscription.auto_renewal_enabled
            },
            'dunning': {
                'failed_payment_count': subscription.failed_payment_count,
                'dunning_level': subscription.dunning_level,
                'last_failed_payment_date': subscription.last_failed_payment_date.isoformat() if subscription.last_failed_payment_date else None,
                'next_retry_date': subscription.next_retry_date.isoformat() if subscription.next_retry_date else None
            },
            'lifetime': {
                'start_date': subscription.start_date.isoformat() if subscription.start_date else None,
                'lifetime_days': (timezone.now().date() - subscription.start_date.date()).days if subscription.start_date else 0,
                'average_monthly_value': str((total_paid / ((timezone.now().date() - subscription.start_date.date()).days / 30)) if subscription.start_date and (timezone.now().date() - subscription.start_date.date()).days > 0 else 0)
            },
            'events': {
                'total_events': subscription.events.count(),
                'recent_events': SubscriptionEventSerializer(
                    subscription.events.order_by('-created_at')[:5],
                    many=True
                ).data
            }
        }

        return Response(stats)

    @extend_schema(
        summary="Get global subscription statistics",
        description="Get aggregated statistics across all subscriptions (admin only).",
        responses={
            200: OpenApiResponse(description="Global subscription statistics")
        }
    )
    @action(detail=False, methods=['get'])
    def global_statistics(self, request):
        """Get global subscription statistics (admin only)"""
        if not request.user.is_staff:
            return Response({
                'status': 'error',
                'message': 'Permission denied'
            }, status=status.HTTP_403_FORBIDDEN)

        queryset = self.get_queryset()

        stats = {
            'overview': {
                'total_subscriptions': queryset.count(),
                'active_subscriptions': queryset.filter(status='active').count(),
                'trial_subscriptions': queryset.filter(status='trial').count(),
                'cancelled_subscriptions': queryset.filter(status='cancelled').count(),
                'expired_subscriptions': queryset.filter(status='expired').count(),
                'past_due_subscriptions': queryset.filter(status='past_due').count(),
                'suspended_subscriptions': queryset.filter(status='suspended').count()
            },
            'revenue': {
                'monthly_recurring_revenue': str(
                    queryset.filter(
                        status='active',
                        billing_period='monthly'
                    ).aggregate(total=Sum('amount'))['total'] or 0
                ),
                'annual_recurring_revenue': str(
                    queryset.filter(status='active').aggregate(total=Sum('amount'))['total'] or 0
                ),
                'average_subscription_value': str(
                    queryset.filter(status='active').aggregate(avg=Sum('amount'))['avg'] or 0
                )
            },
            'billing': {
                'monthly_billing': queryset.filter(billing_period='monthly').count(),
                'quarterly_billing': queryset.filter(billing_period='quarterly').count(),
                'annual_billing': queryset.filter(billing_period='annual').count(),
                'auto_renewal_enabled': queryset.filter(auto_renewal_enabled=True).count()
            },
            'health': {
                'expiring_soon': queryset.filter(
                    next_billing_date__lte=timezone.now() + timedelta(days=7),
                    status='active'
                ).count(),
                'failed_payments': queryset.filter(failed_payment_count__gt=0).count(),
                'high_dunning_level': queryset.filter(dunning_level__gte=3).count()
            }
        }

        return Response(stats)
