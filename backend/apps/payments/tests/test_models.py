"""
Test cases for payment models
"""

from decimal import Decimal
from django.test import TestCase
from django.utils import timezone
from apps.payments.models import (
    StripeCustomer,
    StripePayment,
    StripeSubscription,
    StripeWebhookEvent,
    StripePayout
)
from apps.users.models import User


class StripeCustomerModelTestCase(TestCase):
    """Test StripeCustomer model"""

    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )

    def test_create_stripe_customer(self):
        """Test creating a Stripe customer"""
        customer = StripeCustomer.objects.create(
            user=self.user,
            stripe_customer_id='cus_test123',
            email=self.user.email
        )

        self.assertEqual(customer.user, self.user)
        self.assertEqual(customer.stripe_customer_id, 'cus_test123')
        self.assertEqual(str(customer), f"{self.user.email} (cus_test123)")

    def test_unique_stripe_customer_id(self):
        """Test that stripe_customer_id must be unique"""
        StripeCustomer.objects.create(
            user=self.user,
            stripe_customer_id='cus_test123',
            email=self.user.email
        )

        # Create another user
        user2 = User.objects.create_user(
            email='test2@example.com',
            password='testpass123'
        )

        # Try to create customer with same Stripe ID
        with self.assertRaises(Exception):
            StripeCustomer.objects.create(
                user=user2,
                stripe_customer_id='cus_test123',
                email=user2.email
            )


class StripePaymentModelTestCase(TestCase):
    """Test StripePayment model"""

    def setUp(self):
        """Set up test data"""
        user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )
        self.customer = StripeCustomer.objects.create(
            user=user,
            stripe_customer_id='cus_test123',
            email=user.email
        )

    def test_create_payment(self):
        """Test creating a payment"""
        payment = StripePayment.objects.create(
            stripe_payment_intent_id='pi_test123',
            customer=self.customer,
            amount=Decimal('99.99'),
            currency='USD',
            status='succeeded'
        )

        self.assertEqual(payment.amount, Decimal('99.99'))
        self.assertEqual(payment.currency, 'USD')
        self.assertTrue(payment.is_successful())

    def test_is_refundable(self):
        """Test is_refundable method"""
        payment = StripePayment.objects.create(
            stripe_payment_intent_id='pi_test123',
            customer=self.customer,
            amount=Decimal('100.00'),
            currency='USD',
            status='succeeded',
            amount_refunded=Decimal('0.00')
        )

        # Should be refundable
        self.assertTrue(payment.is_refundable())

        # After full refund
        payment.amount_refunded = Decimal('100.00')
        payment.save()
        self.assertFalse(payment.is_refundable())

    def test_remaining_refundable_amount(self):
        """Test remaining_refundable_amount calculation"""
        payment = StripePayment.objects.create(
            stripe_payment_intent_id='pi_test123',
            customer=self.customer,
            amount=Decimal('100.00'),
            currency='USD',
            status='succeeded',
            amount_refunded=Decimal('30.00')
        )

        remaining = payment.remaining_refundable_amount()
        self.assertEqual(remaining, Decimal('70.00'))


class StripeWebhookEventModelTestCase(TestCase):
    """Test StripeWebhookEvent model"""

    def test_create_webhook_event(self):
        """Test creating a webhook event"""
        event = StripeWebhookEvent.objects.create(
            stripe_event_id='evt_test123',
            event_type='payment_intent.succeeded',
            data={'test': 'data'},
            stripe_created_at=timezone.now()
        )

        self.assertFalse(event.processed)
        self.assertEqual(event.retry_count, 0)

    def test_mark_processed(self):
        """Test marking event as processed"""
        event = StripeWebhookEvent.objects.create(
            stripe_event_id='evt_test123',
            event_type='payment_intent.succeeded',
            data={'test': 'data'},
            stripe_created_at=timezone.now()
        )

        event.mark_processed()

        self.assertTrue(event.processed)
        self.assertIsNotNone(event.processed_at)

    def test_mark_failed(self):
        """Test marking event as failed"""
        event = StripeWebhookEvent.objects.create(
            stripe_event_id='evt_test123',
            event_type='payment_intent.succeeded',
            data={'test': 'data'},
            stripe_created_at=timezone.now()
        )

        event.mark_failed("Test error")

        self.assertEqual(event.error_message, "Test error")
        self.assertEqual(event.retry_count, 1)

        # Try again
        event.mark_failed("Another error")
        self.assertEqual(event.retry_count, 2)


class StripePayoutModelTestCase(TestCase):
    """Test StripePayout model"""

    def test_create_payout(self):
        """Test creating a payout"""
        payout = StripePayout.objects.create(
            stripe_payout_id='po_test123',
            amount=Decimal('500.00'),
            currency='USD',
            status='paid',
            arrival_date=timezone.now().date()
        )

        self.assertEqual(payout.amount, Decimal('500.00'))
        self.assertTrue(payout.is_completed())

    def test_is_completed(self):
        """Test is_completed method"""
        payout = StripePayout.objects.create(
            stripe_payout_id='po_test123',
            amount=Decimal('500.00'),
            currency='USD',
            status='pending'
        )

        self.assertFalse(payout.is_completed())

        payout.status = 'paid'
        payout.save()

        self.assertTrue(payout.is_completed())
