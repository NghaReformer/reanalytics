"""
Stripe webhook event handlers
Processes all webhook events from Stripe with idempotent processing
"""

import logging
from decimal import Decimal
from typing import Dict, Any
from django.utils import timezone
from django.db import transaction

from apps.payments.models import (
    StripeCustomer,
    StripePayment,
    StripeSubscription,
    StripeWebhookEvent,
    StripePayout
)

logger = logging.getLogger(__name__)


class StripeWebhookHandler:
    """
    Central handler for all Stripe webhook events
    Routes events to specific handlers based on event type
    """

    @classmethod
    def handle_event(cls, event_data: Dict[str, Any]) -> bool:
        """
        Main entry point for webhook processing

        Args:
            event_data: Full event data from Stripe

        Returns:
            bool: True if processed successfully, False otherwise
        """
        event_id = event_data.get('id')
        event_type = event_data.get('type')

        logger.info(f"Processing webhook event: {event_type} ({event_id})")

        # Check if event already processed (idempotency)
        if StripeWebhookEvent.objects.filter(stripe_event_id=event_id).exists():
            logger.info(f"Event {event_id} already processed, skipping")
            return True

        # Store event in database
        webhook_event = StripeWebhookEvent.objects.create(
            stripe_event_id=event_id,
            event_type=event_type,
            data=event_data,
            api_version=event_data.get('api_version', ''),
            stripe_created_at=timezone.datetime.fromtimestamp(
                event_data.get('created', 0),
                tz=timezone.utc
            )
        )

        try:
            # Route to appropriate handler
            handler_map = {
                # Payment events
                'payment_intent.succeeded': cls.handle_payment_succeeded,
                'payment_intent.payment_failed': cls.handle_payment_failed,
                'payment_intent.canceled': cls.handle_payment_canceled,
                'payment_intent.created': cls.handle_payment_created,
                'charge.refunded': cls.handle_charge_refunded,
                'charge.dispute.created': cls.handle_dispute_created,

                # Subscription events
                'customer.subscription.created': cls.handle_subscription_created,
                'customer.subscription.updated': cls.handle_subscription_updated,
                'customer.subscription.deleted': cls.handle_subscription_deleted,
                'invoice.paid': cls.handle_invoice_paid,
                'invoice.payment_failed': cls.handle_invoice_payment_failed,
                'invoice.upcoming': cls.handle_invoice_upcoming,

                # Customer events
                'customer.created': cls.handle_customer_created,
                'customer.updated': cls.handle_customer_updated,
                'customer.deleted': cls.handle_customer_deleted,

                # Payout events
                'payout.paid': cls.handle_payout_paid,
                'payout.failed': cls.handle_payout_failed,
                'payout.canceled': cls.handle_payout_canceled,
            }

            handler = handler_map.get(event_type)

            if handler:
                handler(event_data)
                webhook_event.mark_processed()
                logger.info(f"Successfully processed event: {event_type} ({event_id})")
                return True
            else:
                logger.warning(f"No handler for event type: {event_type}")
                webhook_event.mark_processed()  # Mark as processed to avoid retries
                return True

        except Exception as e:
            error_msg = f"Error processing event {event_id}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            webhook_event.mark_failed(error_msg)
            return False

    # ==================== PAYMENT EVENT HANDLERS ====================

    @staticmethod
    def handle_payment_created(event_data: Dict[str, Any]):
        """Handle payment_intent.created event"""
        payment_intent = event_data['data']['object']
        payment_intent_id = payment_intent['id']

        logger.info(f"Payment intent created: {payment_intent_id}")
        # Usually no action needed, just logging

    @staticmethod
    @transaction.atomic
    def handle_payment_succeeded(event_data: Dict[str, Any]):
        """Handle payment_intent.succeeded event"""
        payment_intent = event_data['data']['object']
        payment_intent_id = payment_intent['id']

        logger.info(f"Payment succeeded: {payment_intent_id}")

        # Update StripePayment
        try:
            stripe_payment = StripePayment.objects.select_for_update().get(
                stripe_payment_intent_id=payment_intent_id
            )

            stripe_payment.status = 'succeeded'
            stripe_payment.succeeded_at = timezone.now()

            # Extract charge details
            if payment_intent.get('charges') and payment_intent['charges']['data']:
                charge = payment_intent['charges']['data'][0]
                stripe_payment.stripe_charge_id = charge['id']
                stripe_payment.receipt_url = charge.get('receipt_url', '')

                # Extract payment method details
                if charge.get('payment_method_details'):
                    pm_details = charge['payment_method_details']
                    stripe_payment.payment_method_type = pm_details.get('type', '')

                    if pm_details.get('card'):
                        card = pm_details['card']
                        stripe_payment.card_brand = card.get('brand', '')
                        stripe_payment.card_last4 = card.get('last4', '')
                        stripe_payment.card_exp_month = card.get('exp_month')
                        stripe_payment.card_exp_year = card.get('exp_year')

                # Extract fee (in cents, convert to dollars)
                balance_transaction_id = charge.get('balance_transaction')
                if balance_transaction_id:
                    # Note: In production, fetch balance transaction to get exact fee
                    # For now, estimate 2.9% + 30 cents
                    amount = Decimal(str(charge['amount'])) / 100
                    stripe_payment.stripe_fee = (amount * Decimal('0.029')) + Decimal('0.30')

            stripe_payment.save()

            # Update related Transaction
            if stripe_payment.transaction:
                txn = stripe_payment.transaction
                txn.status = 'completed'
                txn.completed_at = timezone.now()
                txn.gateway_fee = stripe_payment.stripe_fee
                txn.save()

                # Trigger commission calculation
                from apps.payments.tasks import calculate_transaction_commissions
                calculate_transaction_commissions.delay(str(txn.id))

            logger.info(f"Updated payment and transaction for {payment_intent_id}")

        except StripePayment.DoesNotExist:
            logger.warning(f"StripePayment not found for {payment_intent_id}")

    @staticmethod
    @transaction.atomic
    def handle_payment_failed(event_data: Dict[str, Any]):
        """Handle payment_intent.payment_failed event"""
        payment_intent = event_data['data']['object']
        payment_intent_id = payment_intent['id']

        logger.warning(f"Payment failed: {payment_intent_id}")

        try:
            stripe_payment = StripePayment.objects.select_for_update().get(
                stripe_payment_intent_id=payment_intent_id
            )

            stripe_payment.status = 'failed'
            stripe_payment.error_code = payment_intent.get('last_payment_error', {}).get('code', '')
            stripe_payment.error_message = payment_intent.get('last_payment_error', {}).get('message', '')
            stripe_payment.save()

            # Update related Transaction
            if stripe_payment.transaction:
                txn = stripe_payment.transaction
                txn.status = 'failed'
                txn.save()

                # Send notification to customer
                from apps.payments.tasks import send_payment_failed_notification
                send_payment_failed_notification.delay(str(stripe_payment.id))

            logger.info(f"Updated payment failure for {payment_intent_id}")

        except StripePayment.DoesNotExist:
            logger.warning(f"StripePayment not found for {payment_intent_id}")

    @staticmethod
    @transaction.atomic
    def handle_payment_canceled(event_data: Dict[str, Any]):
        """Handle payment_intent.canceled event"""
        payment_intent = event_data['data']['object']
        payment_intent_id = payment_intent['id']

        logger.info(f"Payment canceled: {payment_intent_id}")

        try:
            stripe_payment = StripePayment.objects.select_for_update().get(
                stripe_payment_intent_id=payment_intent_id
            )

            stripe_payment.status = 'canceled'
            stripe_payment.canceled_at = timezone.now()
            stripe_payment.save()

            # Update related Transaction
            if stripe_payment.transaction:
                txn = stripe_payment.transaction
                txn.status = 'failed'
                txn.save()

        except StripePayment.DoesNotExist:
            logger.warning(f"StripePayment not found for {payment_intent_id}")

    @staticmethod
    @transaction.atomic
    def handle_charge_refunded(event_data: Dict[str, Any]):
        """Handle charge.refunded event"""
        charge = event_data['data']['object']
        charge_id = charge['id']
        payment_intent_id = charge.get('payment_intent')

        logger.info(f"Charge refunded: {charge_id}")

        try:
            stripe_payment = StripePayment.objects.select_for_update().get(
                stripe_payment_intent_id=payment_intent_id
            )

            # Update refund amount (convert cents to dollars)
            amount_refunded = Decimal(str(charge.get('amount_refunded', 0))) / 100
            stripe_payment.amount_refunded = amount_refunded

            # Check if fully or partially refunded
            if amount_refunded >= stripe_payment.amount:
                stripe_payment.status = 'refunded'
            else:
                stripe_payment.status = 'partially_refunded'

            stripe_payment.save()

            # Update related Transaction
            if stripe_payment.transaction:
                txn = stripe_payment.transaction
                txn.status = 'refunded'
                txn.save()

                # Reverse commissions
                from apps.payments.tasks import reverse_transaction_commissions
                reverse_transaction_commissions.delay(str(txn.id))

        except StripePayment.DoesNotExist:
            logger.warning(f"StripePayment not found for payment intent {payment_intent_id}")

    @staticmethod
    def handle_dispute_created(event_data: Dict[str, Any]):
        """Handle charge.dispute.created event"""
        dispute = event_data['data']['object']
        charge_id = dispute['charge']

        logger.warning(f"Dispute created for charge: {charge_id}")

        # Find related payment and update status
        try:
            stripe_payment = StripePayment.objects.get(stripe_charge_id=charge_id)

            if stripe_payment.transaction:
                txn = stripe_payment.transaction
                txn.status = 'disputed'
                txn.save()

                # Send alert to admin
                from apps.payments.tasks import send_dispute_alert
                send_dispute_alert.delay(str(stripe_payment.id), dispute)

        except StripePayment.DoesNotExist:
            logger.warning(f"StripePayment not found for charge {charge_id}")

    # ==================== SUBSCRIPTION EVENT HANDLERS ====================

    @staticmethod
    @transaction.atomic
    def handle_subscription_created(event_data: Dict[str, Any]):
        """Handle customer.subscription.created event"""
        subscription = event_data['data']['object']
        subscription_id = subscription['id']

        logger.info(f"Subscription created: {subscription_id}")

        # Update or create StripeSubscription
        try:
            stripe_sub = StripeSubscription.objects.get(
                stripe_subscription_id=subscription_id
            )
        except StripeSubscription.DoesNotExist:
            logger.warning(f"StripeSubscription not found for {subscription_id}")
            return

        # Update fields from Stripe
        stripe_sub.status = subscription['status']
        stripe_sub.current_period_start = timezone.datetime.fromtimestamp(
            subscription['current_period_start'],
            tz=timezone.utc
        )
        stripe_sub.current_period_end = timezone.datetime.fromtimestamp(
            subscription['current_period_end'],
            tz=timezone.utc
        )

        if subscription.get('trial_start'):
            stripe_sub.trial_start = timezone.datetime.fromtimestamp(
                subscription['trial_start'],
                tz=timezone.utc
            )

        if subscription.get('trial_end'):
            stripe_sub.trial_end = timezone.datetime.fromtimestamp(
                subscription['trial_end'],
                tz=timezone.utc
            )

        stripe_sub.latest_invoice_id = subscription.get('latest_invoice', '')
        stripe_sub.save()

        # Update related Subscription model
        if stripe_sub.subscription:
            sub = stripe_sub.subscription
            if subscription['status'] == 'active':
                sub.status = 'active'
            elif subscription['status'] == 'trialing':
                sub.status = 'trial'
            sub.save()

    @staticmethod
    @transaction.atomic
    def handle_subscription_updated(event_data: Dict[str, Any]):
        """Handle customer.subscription.updated event"""
        subscription = event_data['data']['object']
        subscription_id = subscription['id']

        logger.info(f"Subscription updated: {subscription_id}")

        try:
            stripe_sub = StripeSubscription.objects.select_for_update().get(
                stripe_subscription_id=subscription_id
            )

            # Update status
            stripe_sub.status = subscription['status']
            stripe_sub.current_period_start = timezone.datetime.fromtimestamp(
                subscription['current_period_start'],
                tz=timezone.utc
            )
            stripe_sub.current_period_end = timezone.datetime.fromtimestamp(
                subscription['current_period_end'],
                tz=timezone.utc
            )
            stripe_sub.cancel_at_period_end = subscription.get('cancel_at_period_end', False)

            if subscription.get('canceled_at'):
                stripe_sub.canceled_at = timezone.datetime.fromtimestamp(
                    subscription['canceled_at'],
                    tz=timezone.utc
                )

            stripe_sub.save()

            # Update related Subscription model
            if stripe_sub.subscription:
                sub = stripe_sub.subscription
                if subscription['status'] == 'canceled':
                    sub.status = 'cancelled'
                    sub.cancelled_at = stripe_sub.canceled_at
                elif subscription['status'] == 'past_due':
                    sub.status = 'past_due'
                    sub.increment_dunning_level()
                elif subscription['status'] == 'active':
                    sub.status = 'active'
                sub.save()

        except StripeSubscription.DoesNotExist:
            logger.warning(f"StripeSubscription not found for {subscription_id}")

    @staticmethod
    @transaction.atomic
    def handle_subscription_deleted(event_data: Dict[str, Any]):
        """Handle customer.subscription.deleted event"""
        subscription = event_data['data']['object']
        subscription_id = subscription['id']

        logger.info(f"Subscription deleted: {subscription_id}")

        try:
            stripe_sub = StripeSubscription.objects.select_for_update().get(
                stripe_subscription_id=subscription_id
            )

            stripe_sub.status = 'canceled'
            stripe_sub.canceled_at = timezone.now()
            stripe_sub.ended_at = timezone.now()
            stripe_sub.save()

            # Update related Subscription model
            if stripe_sub.subscription:
                sub = stripe_sub.subscription
                sub.status = 'cancelled'
                sub.cancelled_at = timezone.now()
                sub.end_date = timezone.now()
                sub.save()

        except StripeSubscription.DoesNotExist:
            logger.warning(f"StripeSubscription not found for {subscription_id}")

    @staticmethod
    @transaction.atomic
    def handle_invoice_paid(event_data: Dict[str, Any]):
        """Handle invoice.paid event"""
        invoice = event_data['data']['object']
        subscription_id = invoice.get('subscription')

        logger.info(f"Invoice paid: {invoice['id']}")

        if subscription_id:
            try:
                stripe_sub = StripeSubscription.objects.select_for_update().get(
                    stripe_subscription_id=subscription_id
                )

                # Update subscription billing info
                if stripe_sub.subscription:
                    sub = stripe_sub.subscription
                    sub.last_billing_date = timezone.now()
                    sub.failed_payment_count = 0
                    sub.dunning_level = 0

                    # Update total paid
                    amount_paid = Decimal(str(invoice.get('amount_paid', 0))) / 100
                    sub.total_paid += amount_paid

                    sub.save()

                    # Create transaction for renewal
                    from apps.payments.tasks import create_subscription_renewal_transaction
                    create_subscription_renewal_transaction.delay(
                        str(sub.id),
                        invoice['id'],
                        str(amount_paid)
                    )

            except StripeSubscription.DoesNotExist:
                logger.warning(f"StripeSubscription not found for {subscription_id}")

    @staticmethod
    @transaction.atomic
    def handle_invoice_payment_failed(event_data: Dict[str, Any]):
        """Handle invoice.payment_failed event"""
        invoice = event_data['data']['object']
        subscription_id = invoice.get('subscription')

        logger.warning(f"Invoice payment failed: {invoice['id']}")

        if subscription_id:
            try:
                stripe_sub = StripeSubscription.objects.select_for_update().get(
                    stripe_subscription_id=subscription_id
                )

                if stripe_sub.subscription:
                    sub = stripe_sub.subscription
                    sub.increment_dunning_level()
                    sub.save()

                    # Send dunning email
                    from apps.payments.tasks import send_dunning_email
                    send_dunning_email.delay(str(sub.id), sub.dunning_level)

            except StripeSubscription.DoesNotExist:
                logger.warning(f"StripeSubscription not found for {subscription_id}")

    @staticmethod
    def handle_invoice_upcoming(event_data: Dict[str, Any]):
        """Handle invoice.upcoming event (7 days before renewal)"""
        invoice = event_data['data']['object']
        subscription_id = invoice.get('subscription')

        logger.info(f"Upcoming invoice: {invoice['id']}")

        if subscription_id:
            try:
                stripe_sub = StripeSubscription.objects.get(
                    stripe_subscription_id=subscription_id
                )

                if stripe_sub.subscription:
                    # Send upcoming renewal notification
                    from apps.payments.tasks import send_renewal_reminder
                    send_renewal_reminder.delay(str(stripe_sub.subscription.id))

            except StripeSubscription.DoesNotExist:
                logger.warning(f"StripeSubscription not found for {subscription_id}")

    # ==================== CUSTOMER EVENT HANDLERS ====================

    @staticmethod
    def handle_customer_created(event_data: Dict[str, Any]):
        """Handle customer.created event"""
        customer = event_data['data']['object']
        logger.info(f"Customer created: {customer['id']}")
        # Usually created from our side, no action needed

    @staticmethod
    def handle_customer_updated(event_data: Dict[str, Any]):
        """Handle customer.updated event"""
        customer = event_data['data']['object']
        customer_id = customer['id']

        logger.info(f"Customer updated: {customer_id}")

        try:
            stripe_customer = StripeCustomer.objects.get(stripe_customer_id=customer_id)
            stripe_customer.email = customer.get('email', stripe_customer.email)
            stripe_customer.default_payment_method = customer.get(
                'invoice_settings', {}
            ).get('default_payment_method', '')
            stripe_customer.save()

        except StripeCustomer.DoesNotExist:
            logger.warning(f"StripeCustomer not found for {customer_id}")

    @staticmethod
    def handle_customer_deleted(event_data: Dict[str, Any]):
        """Handle customer.deleted event"""
        customer = event_data['data']['object']
        customer_id = customer['id']

        logger.warning(f"Customer deleted: {customer_id}")

        # Note: We keep StripeCustomer record for historical purposes
        # Just log the deletion

    # ==================== PAYOUT EVENT HANDLERS ====================

    @staticmethod
    @transaction.atomic
    def handle_payout_paid(event_data: Dict[str, Any]):
        """Handle payout.paid event"""
        payout = event_data['data']['object']
        payout_id = payout['id']

        logger.info(f"Payout paid: {payout_id}")

        try:
            stripe_payout = StripePayout.objects.select_for_update().get(
                stripe_payout_id=payout_id
            )

            stripe_payout.status = 'paid'
            stripe_payout.save()

            # Update related CommissionPayment
            if stripe_payout.commission_payment:
                commission_payment = stripe_payout.commission_payment
                commission_payment.status = 'completed'
                commission_payment.completed_at = timezone.now()
                commission_payment.save()

                # Send confirmation to agent
                from apps.payments.tasks import send_payout_confirmation
                send_payout_confirmation.delay(str(commission_payment.id))

        except StripePayout.DoesNotExist:
            logger.warning(f"StripePayout not found for {payout_id}")

    @staticmethod
    @transaction.atomic
    def handle_payout_failed(event_data: Dict[str, Any]):
        """Handle payout.failed event"""
        payout = event_data['data']['object']
        payout_id = payout['id']

        logger.error(f"Payout failed: {payout_id}")

        try:
            stripe_payout = StripePayout.objects.select_for_update().get(
                stripe_payout_id=payout_id
            )

            stripe_payout.status = 'failed'
            stripe_payout.failure_code = payout.get('failure_code', '')
            stripe_payout.failure_message = payout.get('failure_message', '')
            stripe_payout.save()

            # Update related CommissionPayment
            if stripe_payout.commission_payment:
                commission_payment = stripe_payout.commission_payment
                commission_payment.status = 'failed'
                commission_payment.save()

                # Send alert to admin
                from apps.payments.tasks import send_payout_failure_alert
                send_payout_failure_alert.delay(str(commission_payment.id))

        except StripePayout.DoesNotExist:
            logger.warning(f"StripePayout not found for {payout_id}")

    @staticmethod
    @transaction.atomic
    def handle_payout_canceled(event_data: Dict[str, Any]):
        """Handle payout.canceled event"""
        payout = event_data['data']['object']
        payout_id = payout['id']

        logger.warning(f"Payout canceled: {payout_id}")

        try:
            stripe_payout = StripePayout.objects.select_for_update().get(
                stripe_payout_id=payout_id
            )

            stripe_payout.status = 'canceled'
            stripe_payout.save()

            # Update related CommissionPayment
            if stripe_payout.commission_payment:
                commission_payment = stripe_payout.commission_payment
                commission_payment.status = 'cancelled'
                commission_payment.save()

        except StripePayout.DoesNotExist:
            logger.warning(f"StripePayout not found for {payout_id}")
