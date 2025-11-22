"""
API views for Stripe payment operations
Provides endpoints for payments, subscriptions, and webhooks
"""

import logging
import json
import stripe
from decimal import Decimal
from django.conf import settings
from django.utils import timezone
from django.db import transaction as db_transaction
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from drf_spectacular.utils import extend_schema, OpenApiParameter

from apps.core.throttling import PaymentRateThrottle, WebhookRateThrottle
from apps.payments.webhook_security import stripe_webhook_security, paypal_webhook_security

from apps.payments.models import (
    StripeCustomer,
    StripePayment,
    StripeSubscription,
    StripeWebhookEvent,
    StripePayout,
    PayPalWebhookEvent
)
from apps.payments.serializers import (
    StripeCustomerSerializer,
    StripePaymentSerializer,
    StripeSubscriptionSerializer,
    StripeWebhookEventSerializer,
    StripePayoutSerializer,
    PaymentIntentCreateSerializer,
    PaymentConfirmSerializer,
    PaymentCaptureSerializer,
    RefundRequestSerializer,
    AttachPaymentMethodSerializer,
    SubscriptionCreateSerializer,
    SubscriptionUpdateSerializer,
    SubscriptionCancelSerializer,
    TransactionWithPaymentSerializer,
    PaymentMethodSerializer,
    PayoutCreateSerializer
)
from apps.payments.services import StripeService, StripeServiceError
from apps.payments.services.paypal_webhook_verification import (
    PayPalWebhookVerifier,
    PayPalWebhookVerificationError
)
from apps.payments.tasks import process_stripe_webhook, process_paypal_webhook
from apps.payments.webhooks.paypal_webhooks import PayPalWebhookHandler

logger = logging.getLogger(__name__)


class StripePaymentViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing Stripe payments
    SECURITY: Payment operations are rate limited to 30 requests/minute
    """
    queryset = StripePayment.objects.all()
    serializer_class = StripePaymentSerializer
    permission_classes = [IsAuthenticated]
    throttle_classes = [PaymentRateThrottle]

    def get_queryset(self):
        """Filter payments by user"""
        user = self.request.user

        if user.is_staff:
            return StripePayment.objects.all()

        # Filter by user's customer
        if hasattr(user, 'stripe_customer'):
            return StripePayment.objects.filter(
                customer=user.stripe_customer
            )

        return StripePayment.objects.none()

    @extend_schema(
        request=PaymentIntentCreateSerializer,
        responses={201: StripePaymentSerializer}
    )
    @action(detail=False, methods=['post'])
    def create_payment_intent(self, request):
        """
        Create a payment intent for processing payment

        Returns client_secret for frontend to complete payment
        """
        serializer = PaymentIntentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            # Get or create Stripe customer
            user = request.user
            if hasattr(user, 'stripe_customer'):
                stripe_customer = user.stripe_customer
            else:
                # Create Stripe customer
                customer = StripeService.create_customer(
                    email=user.email,
                    name=user.get_full_name(),
                    metadata={'user_id': str(user.id)}
                )
                stripe_customer = StripeCustomer.objects.create(
                    user=user,
                    stripe_customer_id=customer.id,
                    email=user.email
                )

            # Create payment intent
            payment_intent = StripeService.create_payment_intent(
                amount=serializer.validated_data['amount'],
                currency=serializer.validated_data.get('currency', 'usd'),
                customer_id=stripe_customer.stripe_customer_id,
                payment_method=serializer.validated_data.get('payment_method'),
                metadata=serializer.validated_data.get('metadata', {}),
                description=serializer.validated_data.get('description'),
                statement_descriptor=serializer.validated_data.get('statement_descriptor'),
                capture_method=serializer.validated_data.get('capture_method', 'automatic'),
                idempotency_key=f"pi_{user.id}_{timezone.now().timestamp()}"
            )

            # Create StripePayment record
            stripe_payment = StripePayment.objects.create(
                stripe_payment_intent_id=payment_intent.id,
                customer=stripe_customer,
                amount=serializer.validated_data['amount'],
                currency=serializer.validated_data.get('currency', 'usd'),
                status=payment_intent.status,
                description=serializer.validated_data.get('description', ''),
                metadata=serializer.validated_data.get('metadata', {})
            )

            return Response({
                'payment_intent_id': payment_intent.id,
                'client_secret': payment_intent.client_secret,
                'status': payment_intent.status,
                'payment': StripePaymentSerializer(stripe_payment).data
            }, status=status.HTTP_201_CREATED)

        except StripeServiceError as e:
            logger.error(f"Stripe error creating payment intent: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @extend_schema(
        request=PaymentConfirmSerializer,
        responses={200: StripePaymentSerializer}
    )
    @action(detail=False, methods=['post'])
    def confirm_payment(self, request):
        """
        Confirm a payment intent
        """
        serializer = PaymentConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            payment_intent_id = serializer.validated_data['payment_intent_id']

            # Verify user owns this payment
            stripe_payment = StripePayment.objects.get(
                stripe_payment_intent_id=payment_intent_id
            )

            if stripe_payment.customer.user != request.user and not request.user.is_staff:
                return Response(
                    {'error': 'Permission denied'},
                    status=status.HTTP_403_FORBIDDEN
                )

            # Confirm payment
            payment_intent = StripeService.confirm_payment(payment_intent_id)

            # Update status
            stripe_payment.status = payment_intent.status
            stripe_payment.save()

            return Response(
                StripePaymentSerializer(stripe_payment).data
            )

        except StripePayment.DoesNotExist:
            return Response(
                {'error': 'Payment not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except StripeServiceError as e:
            logger.error(f"Stripe error confirming payment: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @extend_schema(
        request=RefundRequestSerializer,
        responses={200: dict}
    )
    @action(detail=False, methods=['post'])
    def refund(self, request):
        """
        Request a refund for a payment
        """
        serializer = RefundRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            payment_intent_id = serializer.validated_data.get('payment_intent_id')
            charge_id = serializer.validated_data.get('charge_id')

            # Verify user owns this payment
            if payment_intent_id:
                stripe_payment = StripePayment.objects.get(
                    stripe_payment_intent_id=payment_intent_id
                )
            else:
                stripe_payment = StripePayment.objects.get(
                    stripe_charge_id=charge_id
                )

            if stripe_payment.customer.user != request.user and not request.user.is_staff:
                return Response(
                    {'error': 'Permission denied'},
                    status=status.HTTP_403_FORBIDDEN
                )

            # Check if refundable
            if not stripe_payment.is_refundable():
                return Response(
                    {'error': 'Payment is not refundable'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Create refund
            refund = StripeService.refund_payment(
                payment_intent_id=payment_intent_id,
                charge_id=charge_id,
                amount=serializer.validated_data.get('amount'),
                reason=serializer.validated_data.get('reason'),
                metadata=serializer.validated_data.get('metadata', {}),
                idempotency_key=f"refund_{stripe_payment.id}_{timezone.now().timestamp()}"
            )

            return Response({
                'refund_id': refund.id,
                'amount': Decimal(str(refund.amount)) / 100,
                'status': refund.status,
                'reason': refund.reason
            })

        except StripePayment.DoesNotExist:
            return Response(
                {'error': 'Payment not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except StripeServiceError as e:
            logger.error(f"Stripe error creating refund: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @extend_schema(
        responses={200: PaymentMethodSerializer(many=True)}
    )
    @action(detail=False, methods=['get'])
    def payment_methods(self, request):
        """
        List payment methods for the current user
        """
        try:
            if not hasattr(request.user, 'stripe_customer'):
                return Response([])

            stripe_customer = request.user.stripe_customer

            payment_methods = StripeService.list_payment_methods(
                customer_id=stripe_customer.stripe_customer_id,
                type='card',
                limit=10
            )

            # Serialize payment methods
            data = []
            for pm in payment_methods:
                data.append({
                    'id': pm.id,
                    'type': pm.type,
                    'card': pm.card.to_dict() if pm.card else None,
                    'billing_details': pm.billing_details.to_dict() if pm.billing_details else None,
                    'created': pm.created
                })

            return Response(data)

        except StripeServiceError as e:
            logger.error(f"Stripe error listing payment methods: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @extend_schema(
        request=AttachPaymentMethodSerializer,
        responses={200: dict}
    )
    @action(detail=False, methods=['post'])
    def attach_payment_method(self, request):
        """
        Attach a payment method to customer
        """
        serializer = AttachPaymentMethodSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            # Get or create Stripe customer
            if not hasattr(request.user, 'stripe_customer'):
                customer = StripeService.create_customer(
                    email=request.user.email,
                    name=request.user.get_full_name(),
                    metadata={'user_id': str(request.user.id)}
                )
                stripe_customer = StripeCustomer.objects.create(
                    user=request.user,
                    stripe_customer_id=customer.id,
                    email=request.user.email
                )
            else:
                stripe_customer = request.user.stripe_customer

            # Attach payment method
            payment_method = StripeService.attach_payment_method(
                payment_method_id=serializer.validated_data['payment_method_id'],
                customer_id=stripe_customer.stripe_customer_id
            )

            # Set as default if requested
            if serializer.validated_data.get('set_as_default', False):
                StripeService.update_customer(
                    customer_id=stripe_customer.stripe_customer_id,
                    default_payment_method=payment_method.id
                )
                stripe_customer.default_payment_method = payment_method.id
                stripe_customer.save()

            return Response({
                'payment_method_id': payment_method.id,
                'status': 'attached',
                'is_default': serializer.validated_data.get('set_as_default', False)
            })

        except StripeServiceError as e:
            logger.error(f"Stripe error attaching payment method: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class StripeSubscriptionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing and managing Stripe subscriptions
    """
    queryset = StripeSubscription.objects.all()
    serializer_class = StripeSubscriptionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Filter subscriptions by user"""
        user = self.request.user

        if user.is_staff:
            return StripeSubscription.objects.all()

        # Filter by user's subscriptions
        return StripeSubscription.objects.filter(
            subscription__user=user
        )

    @extend_schema(
        request=SubscriptionCreateSerializer,
        responses={201: StripeSubscriptionSerializer}
    )
    @action(detail=False, methods=['post'])
    def create_subscription(self, request):
        """
        Create a new subscription
        """
        serializer = SubscriptionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            # Get or create Stripe customer
            if not hasattr(request.user, 'stripe_customer'):
                customer = StripeService.create_customer(
                    email=request.user.email,
                    name=request.user.get_full_name(),
                    metadata={'user_id': str(request.user.id)}
                )
                stripe_customer = StripeCustomer.objects.create(
                    user=request.user,
                    stripe_customer_id=customer.id,
                    email=request.user.email
                )
            else:
                stripe_customer = request.user.stripe_customer

            # Create subscription
            subscription = StripeService.create_subscription(
                customer_id=stripe_customer.stripe_customer_id,
                price_id=serializer.validated_data['price_id'],
                metadata=serializer.validated_data.get('metadata', {}),
                trial_period_days=serializer.validated_data.get('trial_period_days'),
                idempotency_key=f"sub_{request.user.id}_{timezone.now().timestamp()}"
            )

            return Response({
                'subscription_id': subscription.id,
                'status': subscription.status,
                'client_secret': subscription.latest_invoice.payment_intent.client_secret if (
                    subscription.latest_invoice and
                    subscription.latest_invoice.payment_intent
                ) else None,
                'subscription': subscription.to_dict()
            }, status=status.HTTP_201_CREATED)

        except StripeServiceError as e:
            logger.error(f"Stripe error creating subscription: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @extend_schema(
        request=SubscriptionUpdateSerializer,
        responses={200: StripeSubscriptionSerializer}
    )
    @action(detail=False, methods=['post'])
    def update_subscription(self, request):
        """
        Update a subscription (change plan, etc.)
        """
        serializer = SubscriptionUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            subscription_id = serializer.validated_data['subscription_id']

            # Verify user owns this subscription
            stripe_sub = StripeSubscription.objects.get(
                stripe_subscription_id=subscription_id
            )

            if stripe_sub.subscription.user != request.user and not request.user.is_staff:
                return Response(
                    {'error': 'Permission denied'},
                    status=status.HTTP_403_FORBIDDEN
                )

            # Update subscription
            subscription = StripeService.update_subscription(
                subscription_id=subscription_id,
                price_id=serializer.validated_data.get('price_id'),
                metadata=serializer.validated_data.get('metadata', {})
            )

            # Update local record
            stripe_sub.status = subscription.status
            stripe_sub.save()

            return Response(
                StripeSubscriptionSerializer(stripe_sub).data
            )

        except StripeSubscription.DoesNotExist:
            return Response(
                {'error': 'Subscription not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except StripeServiceError as e:
            logger.error(f"Stripe error updating subscription: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @extend_schema(
        request=SubscriptionCancelSerializer,
        responses={200: StripeSubscriptionSerializer}
    )
    @action(detail=True, methods=['delete'])
    def cancel_subscription(self, request, pk=None):
        """
        Cancel a subscription
        """
        try:
            stripe_sub = self.get_object()

            # Verify user owns this subscription
            if stripe_sub.subscription.user != request.user and not request.user.is_staff:
                return Response(
                    {'error': 'Permission denied'},
                    status=status.HTTP_403_FORBIDDEN
                )

            at_period_end = request.data.get('at_period_end', False)
            prorate = request.data.get('prorate', False)

            # Cancel subscription
            subscription = StripeService.cancel_subscription(
                subscription_id=stripe_sub.stripe_subscription_id,
                at_period_end=at_period_end,
                prorate=prorate
            )

            # Update local record
            stripe_sub.status = subscription.status if not at_period_end else stripe_sub.status
            stripe_sub.cancel_at_period_end = at_period_end
            if not at_period_end:
                stripe_sub.canceled_at = timezone.now()
            stripe_sub.save()

            return Response(
                StripeSubscriptionSerializer(stripe_sub).data
            )

        except StripeServiceError as e:
            logger.error(f"Stripe error canceling subscription: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


@extend_schema(
    request=None,
    responses={200: dict}
)
@api_view(['POST'])
@permission_classes([AllowAny])
@csrf_exempt
@stripe_webhook_security  # SECURITY: IP whitelisting + rate limiting + signature verification
def stripe_webhook(request):
    """
    Webhook endpoint for Stripe events

    SECURITY LAYERS:
    1. IP whitelisting - Only accepts requests from Stripe's webhook servers
    2. Rate limiting - Max 200 requests/minute per IP to prevent abuse
    3. Signature verification - Validates HMAC signature from Stripe
    4. Idempotency - Prevents duplicate event processing

    Processes events asynchronously to avoid blocking Stripe's webhook delivery.
    """
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')

    try:
        # Verify webhook signature
        event = StripeService.construct_event(
            payload=payload,
            sig_header=sig_header,
            webhook_secret=settings.STRIPE_WEBHOOK_SECRET
        )

        logger.info(f"Received Stripe webhook: {event['type']} ({event['id']})")

        # Process event asynchronously
        process_stripe_webhook.delay(event.to_dict())

        # Return 200 immediately to acknowledge receipt
        return HttpResponse(status=200)

    except ValueError as e:
        logger.error(f"Invalid webhook payload: {str(e)}")
        return HttpResponse(status=400)

    except stripe.error.SignatureVerificationError as e:
        logger.error(f"Invalid webhook signature: {str(e)}")
        return HttpResponse(status=400)

    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}", exc_info=True)
        # Still return 200 to avoid retries for unrecoverable errors
        return HttpResponse(status=200)


@extend_schema(
    request=None,
    responses={200: dict}
)
@api_view(['POST'])
@permission_classes([AllowAny])
@csrf_exempt
@paypal_webhook_security  # SECURITY: IP whitelisting + rate limiting + signature verification
def paypal_webhook(request):
    """
    Webhook endpoint for PayPal events

    SECURITY LAYERS:
    1. IP whitelisting - Only accepts requests from PayPal's webhook servers
    2. Rate limiting - Max 200 requests/minute per IP to prevent abuse
    3. Signature verification - Validates webhook signature via PayPal API
    4. Idempotency - Prevents duplicate event processing

    Process:
    1. Verify IP is from PayPal (whitelist check)
    2. Verify signature with PayPal API
    3. Store event in database
    4. Process event asynchronously
    5. Return 200 to acknowledge receipt
    """
    try:
        # Get raw body for signature verification
        raw_body = request.body.decode('utf-8')

        # Parse JSON
        try:
            event_data = json.loads(raw_body) if raw_body else {}
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in PayPal webhook: {str(e)}")
            return HttpResponse(status=400)

        event_type = event_data.get('event_type', 'unknown')
        event_id = event_data.get('id', 'unknown')

        logger.info(f"Received PayPal webhook: {event_type} ({event_id})")

        # Verify webhook signature using PayPal's API
        try:
            is_valid = PayPalWebhookVerifier.verify_request(request)

            if not is_valid:
                logger.error(
                    f"Invalid PayPal webhook signature for event {event_id}",
                    extra={'security_event': True, 'event_type': event_type}
                )
                return HttpResponse(status=400)

            logger.info(f"PayPal webhook signature verified for event {event_id}")

        except PayPalWebhookVerificationError as e:
            logger.error(
                f"PayPal webhook verification error: {str(e)}",
                extra={'security_event': True}
            )
            return HttpResponse(status=400)

        # Process event asynchronously
        # The handler will check for idempotency
        process_paypal_webhook.delay(event_data)

        # Return 200 immediately to acknowledge receipt
        return HttpResponse(status=200)

    except Exception as e:
        logger.error(f"Error processing PayPal webhook: {str(e)}", exc_info=True)
        # Return 200 to avoid retries for unrecoverable errors
        return HttpResponse(status=200)


class StripeWebhookEventViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing webhook events (admin only)
    """
    queryset = StripeWebhookEvent.objects.all()
    serializer_class = StripeWebhookEventSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Only staff can view webhook events"""
        if self.request.user.is_staff:
            return StripeWebhookEvent.objects.all()
        return StripeWebhookEvent.objects.none()

    @action(detail=True, methods=['post'])
    def retry(self, request, pk=None):
        """Retry processing a failed webhook event"""
        webhook_event = self.get_object()

        if webhook_event.processed:
            return Response(
                {'error': 'Event already processed'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Retry processing
        process_stripe_webhook.delay(webhook_event.data)

        return Response({'status': 'Retry scheduled'})


class StripePayoutViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing Stripe payouts (admin only)
    """
    queryset = StripePayout.objects.all()
    serializer_class = StripePayoutSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Only staff can view payouts"""
        if self.request.user.is_staff:
            return StripePayout.objects.all()
        return StripePayout.objects.none()
