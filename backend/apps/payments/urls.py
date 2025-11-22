"""
URL routing for payments API
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.payments.views import (
    StripePaymentViewSet,
    StripeSubscriptionViewSet,
    StripeWebhookEventViewSet,
    StripePayoutViewSet,
    stripe_webhook,
    paypal_webhook
)

app_name = 'payments'

router = DefaultRouter()
router.register(r'payments', StripePaymentViewSet, basename='payment')
router.register(r'subscriptions', StripeSubscriptionViewSet, basename='subscription')
router.register(r'webhook-events', StripeWebhookEventViewSet, basename='webhook-event')
router.register(r'payouts', StripePayoutViewSet, basename='payout')

urlpatterns = [
    # Webhook endpoints (must be before router URLs)
    path('stripe/webhook/', stripe_webhook, name='stripe-webhook'),
    path('paypal/webhook/', paypal_webhook, name='paypal-webhook'),

    # ViewSet routes
    path('stripe/', include(router.urls)),
]
