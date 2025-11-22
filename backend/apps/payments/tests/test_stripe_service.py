"""
Test cases for Stripe service
"""

import pytest
from decimal import Decimal
from unittest.mock import Mock, patch
from django.test import TestCase
from apps.payments.services import StripeService, StripeServiceError


class StripeServiceTestCase(TestCase):
    """Test cases for StripeService"""

    @patch('stripe.PaymentIntent.create')
    def test_create_payment_intent_success(self, mock_create):
        """Test successful payment intent creation"""
        # Mock Stripe response
        mock_payment_intent = Mock()
        mock_payment_intent.id = 'pi_test123'
        mock_payment_intent.client_secret = 'pi_test123_secret_456'
        mock_payment_intent.status = 'requires_payment_method'
        mock_create.return_value = mock_payment_intent

        # Call service
        result = StripeService.create_payment_intent(
            amount=Decimal('99.99'),
            currency='usd',
            customer_id='cus_test123'
        )

        # Assertions
        self.assertEqual(result.id, 'pi_test123')
        self.assertEqual(result.status, 'requires_payment_method')
        mock_create.assert_called_once()

    @patch('stripe.PaymentIntent.create')
    def test_create_payment_intent_with_metadata(self, mock_create):
        """Test payment intent creation with metadata"""
        mock_payment_intent = Mock()
        mock_payment_intent.id = 'pi_test123'
        mock_create.return_value = mock_payment_intent

        metadata = {'transaction_id': 'txn_123', 'product_id': 'prod_456'}

        StripeService.create_payment_intent(
            amount=Decimal('50.00'),
            currency='usd',
            metadata=metadata
        )

        # Check metadata was passed
        call_kwargs = mock_create.call_args[1]
        self.assertEqual(call_kwargs['metadata'], metadata)

    @patch('stripe.Customer.create')
    def test_create_customer_success(self, mock_create):
        """Test successful customer creation"""
        mock_customer = Mock()
        mock_customer.id = 'cus_test123'
        mock_customer.email = 'test@example.com'
        mock_create.return_value = mock_customer

        result = StripeService.create_customer(
            email='test@example.com',
            name='Test User'
        )

        self.assertEqual(result.id, 'cus_test123')
        self.assertEqual(result.email, 'test@example.com')

    @patch('stripe.Subscription.create')
    def test_create_subscription_success(self, mock_create):
        """Test successful subscription creation"""
        mock_subscription = Mock()
        mock_subscription.id = 'sub_test123'
        mock_subscription.status = 'active'
        mock_create.return_value = mock_subscription

        result = StripeService.create_subscription(
            customer_id='cus_test123',
            price_id='price_test456'
        )

        self.assertEqual(result.id, 'sub_test123')
        self.assertEqual(result.status, 'active')

    @patch('stripe.Refund.create')
    def test_refund_payment_success(self, mock_create):
        """Test successful refund creation"""
        mock_refund = Mock()
        mock_refund.id = 'ref_test123'
        mock_refund.status = 'succeeded'
        mock_create.return_value = mock_refund

        result = StripeService.refund_payment(
            payment_intent_id='pi_test123',
            amount=Decimal('50.00'),
            reason='requested_by_customer'
        )

        self.assertEqual(result.id, 'ref_test123')
        self.assertEqual(result.status, 'succeeded')

    def test_refund_payment_missing_ids(self):
        """Test refund fails without payment_intent_id or charge_id"""
        with self.assertRaises(StripeServiceError):
            StripeService.refund_payment(
                payment_intent_id=None,
                charge_id=None
            )

    @patch('stripe.Payout.create')
    def test_create_payout_success(self, mock_create):
        """Test successful payout creation"""
        mock_payout = Mock()
        mock_payout.id = 'po_test123'
        mock_payout.status = 'paid'
        mock_payout.arrival_date = 1234567890
        mock_create.return_value = mock_payout

        result = StripeService.create_payout(
            amount=Decimal('100.00'),
            currency='usd',
            description='Commission payout'
        )

        self.assertEqual(result.id, 'po_test123')
        self.assertEqual(result.status, 'paid')


class StripeWebhookConstructionTestCase(TestCase):
    """Test webhook signature verification"""

    @patch('stripe.Webhook.construct_event')
    def test_construct_event_success(self, mock_construct):
        """Test successful webhook event construction"""
        mock_event = Mock()
        mock_event.id = 'evt_test123'
        mock_event.type = 'payment_intent.succeeded'
        mock_construct.return_value = mock_event

        payload = b'{"id": "evt_test123"}'
        sig_header = 'test_signature'
        webhook_secret = 'whsec_test'

        result = StripeService.construct_event(
            payload=payload,
            sig_header=sig_header,
            webhook_secret=webhook_secret
        )

        self.assertEqual(result.id, 'evt_test123')
        self.assertEqual(result.type, 'payment_intent.succeeded')


# Integration tests (require Stripe test API key)
@pytest.mark.integration
class StripeIntegrationTestCase(TestCase):
    """
    Integration tests with real Stripe API
    Only run these with test API keys configured
    """

    def setUp(self):
        """Skip if no Stripe keys configured"""
        from django.conf import settings
        if not settings.STRIPE_SECRET_KEY:
            self.skipTest("Stripe API key not configured")

    def test_create_test_customer(self):
        """Test creating a real test customer"""
        customer = StripeService.create_customer(
            email='test@example.com',
            name='Test User'
        )

        self.assertTrue(customer.id.startswith('cus_'))
        self.assertEqual(customer.email, 'test@example.com')

        # Clean up
        StripeService.delete_customer(customer.id)
