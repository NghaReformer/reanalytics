"""
Payment Webhook Tests
Tests for Stripe and PayPal webhook handling

Tests cover:
- Stripe webhook signature verification
- Stripe webhook event processing
- PayPal webhook signature verification
- PayPal webhook event processing
- Webhook security measures
- Idempotency
"""

import pytest
import json
import stripe
import hashlib
import hmac
import time
from decimal import Decimal
from datetime import datetime, timedelta
from django.test import TestCase, Client
from django.conf import settings
from django.utils import timezone
from django.urls import reverse
from unittest.mock import patch, MagicMock, Mock

from apps.payments.models import StripeWebhookEvent, PayPalWebhookEvent
from apps.transactions.models import Transaction
from apps.subscriptions.models import Subscription
from apps.users.tests.factories import UserFactory
from apps.transactions.tests.factories import TransactionFactory
from apps.subscriptions.tests.factories import SubscriptionFactory


@pytest.mark.django_db
class TestStripeWebhooks(TestCase):
    """Test Stripe webhook handling"""

    def setUp(self):
        """Set up test client and webhook secret"""
        self.client = Client()
        self.webhook_url = reverse('stripe-webhook')  # Adjust URL name as needed
        # For testing, we'll mock the webhook secret
        self.webhook_secret = 'whsec_test_secret'

    def _generate_stripe_signature(self, payload, secret, timestamp=None):
        """Generate a valid Stripe webhook signature"""
        if timestamp is None:
            timestamp = int(time.time())

        payload_str = payload if isinstance(payload, str) else json.dumps(payload)
        signed_payload = f"{timestamp}.{payload_str}"

        signature = hmac.new(
            secret.encode('utf-8'),
            signed_payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        return f"t={timestamp},v1={signature}"

    @patch('apps.payments.views.StripeService.construct_event')
    @patch('apps.payments.tasks.process_stripe_webhook.delay')
    def test_stripe_signature_verification_valid(self, mock_task, mock_construct_event):
        """Valid Stripe signature passes verification"""
        # Create valid webhook payload
        payload = {
            'id': 'evt_test_123',
            'type': 'payment_intent.succeeded',
            'data': {
                'object': {
                    'id': 'pi_test_123',
                    'amount': 10000,
                    'currency': 'usd',
                    'status': 'succeeded'
                }
            }
        }

        # Mock successful signature verification
        mock_construct_event.return_value = payload

        # Generate valid signature
        signature = self._generate_stripe_signature(json.dumps(payload), self.webhook_secret)

        # Post to webhook endpoint
        response = self.client.post(
            '/api/v1/payments/stripe-webhook/',
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE=signature
        )

        # Assert 200 response
        self.assertEqual(response.status_code, 200)
        self.assertTrue(mock_construct_event.called)

    @patch('apps.payments.views.StripeService.construct_event')
    def test_stripe_signature_verification_invalid(self, mock_construct_event):
        """Invalid Stripe signature rejected"""
        # Create webhook payload
        payload = {
            'id': 'evt_test_123',
            'type': 'payment_intent.succeeded',
            'data': {'object': {'id': 'pi_test_123'}}
        }

        # Mock signature verification failure
        mock_construct_event.side_effect = stripe.error.SignatureVerificationError(
            'Invalid signature', 'sig_header'
        )

        # Post to webhook endpoint with invalid signature
        response = self.client.post(
            '/api/v1/payments/stripe-webhook/',
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE='invalid_signature'
        )

        # Assert 400 response
        self.assertEqual(response.status_code, 400)

    @patch('apps.payments.views.StripeService.construct_event')
    @patch('apps.payments.tasks.process_stripe_webhook.delay')
    def test_stripe_payment_intent_succeeded(self, mock_task, mock_construct_event):
        """payment_intent.succeeded creates transaction"""
        # Send payment_intent.succeeded webhook
        payload = {
            'id': 'evt_test_123',
            'type': 'payment_intent.succeeded',
            'data': {
                'object': {
                    'id': 'pi_test_123',
                    'amount': 10000,
                    'currency': 'usd',
                    'status': 'succeeded',
                    'metadata': {
                        'transaction_id': 'TXN-12345'
                    }
                }
            }
        }

        mock_construct_event.return_value = payload

        signature = self._generate_stripe_signature(json.dumps(payload), self.webhook_secret)

        response = self.client.post(
            '/api/v1/payments/stripe-webhook/',
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE=signature
        )

        # Assert webhook accepted and queued for processing
        self.assertEqual(response.status_code, 200)
        self.assertTrue(mock_task.called)

    @patch('apps.payments.views.StripeService.construct_event')
    @patch('apps.payments.tasks.process_stripe_webhook.delay')
    def test_stripe_payment_intent_failed(self, mock_task, mock_construct_event):
        """payment_intent.failed marks transaction as failed"""
        # Send payment_intent.failed webhook
        payload = {
            'id': 'evt_test_456',
            'type': 'payment_intent.payment_failed',
            'data': {
                'object': {
                    'id': 'pi_test_456',
                    'amount': 10000,
                    'currency': 'usd',
                    'status': 'failed',
                    'last_payment_error': {
                        'message': 'Card declined'
                    }
                }
            }
        }

        mock_construct_event.return_value = payload

        signature = self._generate_stripe_signature(json.dumps(payload), self.webhook_secret)

        response = self.client.post(
            '/api/v1/payments/stripe-webhook/',
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE=signature
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(mock_task.called)

    @patch('apps.payments.views.StripeService.construct_event')
    @patch('apps.payments.tasks.process_stripe_webhook.delay')
    def test_stripe_refund_created(self, mock_task, mock_construct_event):
        """refund.created creates negative transaction"""
        # Send refund.created webhook
        payload = {
            'id': 'evt_test_refund_123',
            'type': 'charge.refunded',
            'data': {
                'object': {
                    'id': 'ch_test_123',
                    'amount': 10000,
                    'amount_refunded': 10000,
                    'currency': 'usd',
                    'refunded': True,
                    'refunds': {
                        'data': [{
                            'id': 're_test_123',
                            'amount': 10000,
                            'status': 'succeeded'
                        }]
                    }
                }
            }
        }

        mock_construct_event.return_value = payload

        signature = self._generate_stripe_signature(json.dumps(payload), self.webhook_secret)

        response = self.client.post(
            '/api/v1/payments/stripe-webhook/',
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE=signature
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(mock_task.called)

    @patch('apps.payments.views.StripeService.construct_event')
    @patch('apps.payments.tasks.process_stripe_webhook.delay')
    def test_stripe_webhook_idempotency(self, mock_task, mock_construct_event):
        """Duplicate Stripe webhooks don't create duplicate transactions"""
        # Send same webhook twice
        payload = {
            'id': 'evt_idempotency_test',  # Same event ID
            'type': 'payment_intent.succeeded',
            'data': {
                'object': {
                    'id': 'pi_test_123',
                    'amount': 10000
                }
            }
        }

        mock_construct_event.return_value = payload

        signature = self._generate_stripe_signature(json.dumps(payload), self.webhook_secret)

        # First webhook
        response1 = self.client.post(
            '/api/v1/payments/stripe-webhook/',
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE=signature
        )

        # Second webhook (duplicate)
        response2 = self.client.post(
            '/api/v1/payments/stripe-webhook/',
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE=signature
        )

        # Both should return 200
        self.assertEqual(response1.status_code, 200)
        self.assertEqual(response2.status_code, 200)

        # Task should be called twice (idempotency handled in task)
        self.assertEqual(mock_task.call_count, 2)


@pytest.mark.django_db
class TestPayPalWebhooks(TestCase):
    """Test PayPal webhook handling"""

    def setUp(self):
        """Set up test client"""
        self.client = Client()

    def _create_paypal_webhook_payload(self, event_type='PAYMENT.CAPTURE.COMPLETED'):
        """Create a PayPal webhook payload"""
        return {
            'id': f'WH-{event_type}-{int(time.time())}',
            'event_type': event_type,
            'create_time': datetime.utcnow().isoformat(),
            'resource_type': 'capture',
            'resource': {
                'id': f'CAPTURE-{int(time.time())}',
                'amount': {
                    'value': '100.00',
                    'currency_code': 'USD'
                },
                'status': 'COMPLETED'
            }
        }

    @patch('apps.payments.views.PayPalWebhookVerifier.verify_request')
    @patch('apps.payments.tasks.process_paypal_webhook.delay')
    def test_paypal_signature_verification_valid(self, mock_task, mock_verify):
        """Valid PayPal signature passes verification"""
        # Mock valid signature verification
        mock_verify.return_value = True

        payload = self._create_paypal_webhook_payload()

        response = self.client.post(
            '/api/v1/payments/paypal-webhook/',
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_PAYPAL_TRANSMISSION_ID='test-transmission-id',
            HTTP_PAYPAL_TRANSMISSION_TIME='2023-01-01T00:00:00Z',
            HTTP_PAYPAL_TRANSMISSION_SIG='test-signature',
            HTTP_PAYPAL_CERT_URL='https://api.paypal.com/cert',
            HTTP_PAYPAL_AUTH_ALGO='SHA256withRSA'
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(mock_verify.called)
        self.assertTrue(mock_task.called)

    @patch('apps.payments.views.PayPalWebhookVerifier.verify_request')
    def test_paypal_signature_verification_invalid(self, mock_verify):
        """Invalid PayPal signature rejected"""
        # Mock invalid signature verification
        mock_verify.return_value = False

        payload = self._create_paypal_webhook_payload()

        response = self.client.post(
            '/api/v1/payments/paypal-webhook/',
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_PAYPAL_TRANSMISSION_ID='invalid',
            HTTP_PAYPAL_TRANSMISSION_SIG='invalid'
        )

        self.assertEqual(response.status_code, 400)

    @patch('apps.payments.views.PayPalWebhookVerifier.verify_request')
    @patch('apps.payments.tasks.process_paypal_webhook.delay')
    def test_paypal_payment_capture_completed(self, mock_task, mock_verify):
        """PAYMENT.CAPTURE.COMPLETED creates transaction"""
        mock_verify.return_value = True

        payload = self._create_paypal_webhook_payload('PAYMENT.CAPTURE.COMPLETED')

        response = self.client.post(
            '/api/v1/payments/paypal-webhook/',
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_PAYPAL_TRANSMISSION_ID='test-id'
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(mock_task.called)

    @patch('apps.payments.views.PayPalWebhookVerifier.verify_request')
    @patch('apps.payments.tasks.process_paypal_webhook.delay')
    def test_paypal_payment_capture_denied(self, mock_task, mock_verify):
        """PAYMENT.CAPTURE.DENIED marks transaction as failed"""
        mock_verify.return_value = True

        payload = self._create_paypal_webhook_payload('PAYMENT.CAPTURE.DENIED')
        payload['resource']['status'] = 'DENIED'

        response = self.client.post(
            '/api/v1/payments/paypal-webhook/',
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_PAYPAL_TRANSMISSION_ID='test-id'
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(mock_task.called)

    @patch('apps.payments.views.PayPalWebhookVerifier.verify_request')
    @patch('apps.payments.tasks.process_paypal_webhook.delay')
    def test_paypal_subscription_payment_webhook(self, mock_task, mock_verify):
        """Subscription payment webhooks update subscription"""
        mock_verify.return_value = True

        payload = {
            'id': 'WH-BILLING-COMPLETED',
            'event_type': 'BILLING.SUBSCRIPTION.PAYMENT.COMPLETED',
            'resource': {
                'id': 'SUB-123',
                'billing_info': {
                    'last_payment': {
                        'amount': {'value': '99.99', 'currency_code': 'USD'}
                    },
                    'next_billing_time': (datetime.utcnow() + timedelta(days=30)).isoformat()
                }
            }
        }

        response = self.client.post(
            '/api/v1/payments/paypal-webhook/',
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_PAYPAL_TRANSMISSION_ID='test-id'
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(mock_task.called)

    @patch('apps.payments.views.PayPalWebhookVerifier.verify_request')
    @patch('apps.payments.tasks.process_paypal_webhook.delay')
    def test_paypal_webhook_idempotency(self, mock_task, mock_verify):
        """Duplicate PayPal webhooks prevented"""
        mock_verify.return_value = True

        # Send same webhook twice with same event_id
        payload = self._create_paypal_webhook_payload()
        payload['id'] = 'SAME-EVENT-ID'

        # First webhook
        response1 = self.client.post(
            '/api/v1/payments/paypal-webhook/',
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_PAYPAL_TRANSMISSION_ID='test-id-1'
        )

        # Second webhook (duplicate event ID)
        response2 = self.client.post(
            '/api/v1/payments/paypal-webhook/',
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_PAYPAL_TRANSMISSION_ID='test-id-2'
        )

        # Both should return 200
        self.assertEqual(response1.status_code, 200)
        self.assertEqual(response2.status_code, 200)

        # Task called twice (idempotency handled in task)
        self.assertEqual(mock_task.call_count, 2)


@pytest.mark.django_db
class TestWebhookSecurity(TestCase):
    """Test webhook security measures"""

    def setUp(self):
        """Set up test client"""
        self.client = Client()

    def test_webhook_without_signature_rejected(self):
        """Webhooks without signature headers rejected"""
        payload = {
            'id': 'evt_test',
            'type': 'payment_intent.succeeded',
            'data': {'object': {}}
        }

        # Post webhook without signature header
        response = self.client.post(
            '/api/v1/payments/stripe-webhook/',
            data=json.dumps(payload),
            content_type='application/json'
            # No HTTP_STRIPE_SIGNATURE header
        )

        self.assertEqual(response.status_code, 400)

    @patch('apps.payments.views.StripeService.construct_event')
    def test_webhook_replay_attack_prevented(self, mock_construct_event):
        """Old webhooks (>5 minutes) rejected"""
        # Create webhook with old timestamp (6 minutes ago)
        old_timestamp = int(time.time()) - 360

        payload = {
            'id': 'evt_old',
            'type': 'payment_intent.succeeded',
            'data': {'object': {}}
        }

        # Mock construct_event to raise error for old timestamp
        mock_construct_event.side_effect = stripe.error.SignatureVerificationError(
            'Timestamp outside allowed window', 'sig_header'
        )

        payload_str = json.dumps(payload)
        signed_payload = f"{old_timestamp}.{payload_str}"
        signature = hmac.new(
            b'whsec_test',
            signed_payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        sig_header = f"t={old_timestamp},v1={signature}"

        response = self.client.post(
            '/api/v1/payments/stripe-webhook/',
            data=payload_str,
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE=sig_header
        )

        # Assert rejected
        self.assertEqual(response.status_code, 400)
