"""
PayPal webhook event handlers
Processes all webhook events from PayPal with idempotent processing
"""

import logging
from decimal import Decimal
from typing import Dict, Any
from datetime import datetime
from django.utils import timezone
from django.db import transaction

from apps.payments.models import (
    PayPalAccount,
    PayPalPayment,
    PayPalSubscription,
    PayPalWebhookEvent,
    PayPalPayout
)

logger = logging.getLogger(__name__)


class PayPalWebhookHandler:
    """
    Central handler for all PayPal webhook events
    Routes events to specific handlers based on event type
    """

    @classmethod
    def handle_event(cls, event_data: Dict[str, Any]) -> bool:
        """
        Main entry point for webhook processing

        Args:
            event_data: Full event data from PayPal

        Returns:
            bool: True if processed successfully, False otherwise
        """
        event_id = event_data.get('id')
        event_type = event_data.get('event_type')

        logger.info(f"Processing PayPal webhook event: {event_type} ({event_id})")

        # Check if event already processed (idempotency)
        if PayPalWebhookEvent.objects.filter(paypal_event_id=event_id).exists():
            logger.info(f"Event {event_id} already processed, skipping")
            return True

        # Parse creation time
        create_time = event_data.get('create_time')
        if create_time:
            paypal_created_at = datetime.fromisoformat(create_time.replace('Z', '+00:00'))
        else:
            paypal_created_at = timezone.now()

        # Store event in database
        webhook_event = PayPalWebhookEvent.objects.create(
            paypal_event_id=event_id,
            event_type=event_type,
            event_version=event_data.get('event_version', ''),
            data=event_data,
            paypal_created_at=paypal_created_at,
            verified=event_data.get('verified', False)
        )

        try:
            # Route to appropriate handler
            handler_map = {
                # Payment events
                'PAYMENT.CAPTURE.COMPLETED': cls.handle_payment_capture_completed,
                'PAYMENT.CAPTURE.DENIED': cls.handle_payment_capture_denied,
                'PAYMENT.CAPTURE.REFUNDED': cls.handle_payment_capture_refunded,
                'PAYMENT.CAPTURE.REVERSED': cls.handle_payment_capture_reversed,
                'PAYMENT.CAPTURE.PENDING': cls.handle_payment_capture_pending,

                # Order events
                'CHECKOUT.ORDER.APPROVED': cls.handle_order_approved,
                'CHECKOUT.ORDER.COMPLETED': cls.handle_order_completed,

                # Subscription events
                'BILLING.SUBSCRIPTION.CREATED': cls.handle_subscription_created,
                'BILLING.SUBSCRIPTION.ACTIVATED': cls.handle_subscription_activated,
                'BILLING.SUBSCRIPTION.UPDATED': cls.handle_subscription_updated,
                'BILLING.SUBSCRIPTION.CANCELLED': cls.handle_subscription_cancelled,
                'BILLING.SUBSCRIPTION.SUSPENDED': cls.handle_subscription_suspended,
                'BILLING.SUBSCRIPTION.EXPIRED': cls.handle_subscription_expired,
                'BILLING.SUBSCRIPTION.PAYMENT.FAILED': cls.handle_subscription_payment_failed,

                # Payout events
                'PAYMENT.PAYOUTS-ITEM.SUCCEEDED': cls.handle_payout_item_succeeded,
                'PAYMENT.PAYOUTS-ITEM.FAILED': cls.handle_payout_item_failed,
                'PAYMENT.PAYOUTS-ITEM.DENIED': cls.handle_payout_item_denied,
                'PAYMENT.PAYOUTS-ITEM.BLOCKED': cls.handle_payout_item_blocked,
                'PAYMENT.PAYOUTS-ITEM.REFUNDED': cls.handle_payout_item_refunded,
                'PAYMENT.PAYOUTS-ITEM.RETURNED': cls.handle_payout_item_returned,
                'PAYMENT.PAYOUTS-ITEM.CANCELLED': cls.handle_payout_item_cancelled,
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
    @transaction.atomic
    def handle_payment_capture_completed(event_data: Dict[str, Any]):
        """Handle PAYMENT.CAPTURE.COMPLETED event"""
        resource = event_data.get('resource', {})
        capture_id = resource.get('id')

        # Get supplementary data for order ID
        supplementary_data = resource.get('supplementary_data', {})
        order_id = None

        # Try to extract order ID from links or supplementary data
        for link in resource.get('links', []):
            if 'orders' in link.get('href', ''):
                # Extract order ID from URL
                href_parts = link['href'].split('/')
                if 'orders' in href_parts:
                    order_idx = href_parts.index('orders')
                    if len(href_parts) > order_idx + 1:
                        order_id = href_parts[order_idx + 1]
                        break

        logger.info(f"Payment capture completed: {capture_id}")

        try:
            # Find PayPalPayment by capture_id or order_id
            if capture_id:
                paypal_payment = PayPalPayment.objects.select_for_update().filter(
                    paypal_capture_id=capture_id
                ).first()

            if not paypal_payment and order_id:
                paypal_payment = PayPalPayment.objects.select_for_update().filter(
                    paypal_order_id=order_id
                ).first()

            if not paypal_payment:
                logger.warning(f"PayPalPayment not found for capture {capture_id}")
                return

            # Update payment status
            paypal_payment.status = 'completed'
            paypal_payment.paypal_capture_id = capture_id
            paypal_payment.completed_at = timezone.now()

            # Extract fee information
            seller_receivable_breakdown = resource.get('seller_receivable_breakdown', {})
            if seller_receivable_breakdown.get('paypal_fee'):
                fee_value = seller_receivable_breakdown['paypal_fee'].get('value', '0')
                paypal_payment.paypal_fee = Decimal(fee_value)

            # Extract payer information
            if resource.get('payer'):
                payer = resource['payer']
                paypal_payment.payer_id = payer.get('payer_id', '')
                paypal_payment.payer_email = payer.get('email_address', '')
                if payer.get('name'):
                    name_parts = []
                    if payer['name'].get('given_name'):
                        name_parts.append(payer['name']['given_name'])
                    if payer['name'].get('surname'):
                        name_parts.append(payer['name']['surname'])
                    paypal_payment.payer_name = ' '.join(name_parts)

            paypal_payment.save()

            # Update related Transaction
            if paypal_payment.transaction:
                txn = paypal_payment.transaction
                txn.status = 'completed'
                txn.completed_at = timezone.now()
                txn.gateway_fee = paypal_payment.paypal_fee
                txn.save()

                # Trigger commission calculation
                from apps.payments.tasks import calculate_transaction_commissions
                calculate_transaction_commissions.delay(str(txn.id))

            logger.info(f"Updated payment and transaction for capture {capture_id}")

        except Exception as e:
            logger.error(f"Error handling payment capture completed: {str(e)}", exc_info=True)
            raise

    @staticmethod
    @transaction.atomic
    def handle_payment_capture_denied(event_data: Dict[str, Any]):
        """Handle PAYMENT.CAPTURE.DENIED event"""
        resource = event_data.get('resource', {})
        capture_id = resource.get('id')

        logger.warning(f"Payment capture denied: {capture_id}")

        try:
            paypal_payment = PayPalPayment.objects.select_for_update().filter(
                paypal_capture_id=capture_id
            ).first()

            if not paypal_payment:
                logger.warning(f"PayPalPayment not found for capture {capture_id}")
                return

            paypal_payment.status = 'declined'
            paypal_payment.error_message = resource.get('status_details', {}).get('reason', 'Payment denied')
            paypal_payment.save()

            # Update related Transaction
            if paypal_payment.transaction:
                txn = paypal_payment.transaction
                txn.status = 'failed'
                txn.save()

                # Send notification
                from apps.payments.tasks import send_payment_failed_notification
                send_payment_failed_notification.delay(str(paypal_payment.id), 'paypal')

        except Exception as e:
            logger.error(f"Error handling payment capture denied: {str(e)}", exc_info=True)
            raise

    @staticmethod
    @transaction.atomic
    def handle_payment_capture_refunded(event_data: Dict[str, Any]):
        """Handle PAYMENT.CAPTURE.REFUNDED event"""
        resource = event_data.get('resource', {})
        refund_id = resource.get('id')

        # Get the capture ID from links
        capture_id = None
        for link in resource.get('links', []):
            if link.get('rel') == 'up':
                href_parts = link['href'].split('/')
                if 'captures' in href_parts:
                    capture_idx = href_parts.index('captures')
                    if len(href_parts) > capture_idx + 1:
                        capture_id = href_parts[capture_idx + 1]
                        break

        logger.info(f"Payment capture refunded: {refund_id}")

        try:
            if not capture_id:
                logger.warning(f"Could not extract capture_id from refund {refund_id}")
                return

            paypal_payment = PayPalPayment.objects.select_for_update().filter(
                paypal_capture_id=capture_id
            ).first()

            if not paypal_payment:
                logger.warning(f"PayPalPayment not found for capture {capture_id}")
                return

            # Update refund amount
            refund_amount = Decimal(resource.get('amount', {}).get('value', '0'))
            paypal_payment.amount_refunded += refund_amount

            # Check if fully or partially refunded
            if paypal_payment.amount_refunded >= paypal_payment.amount:
                paypal_payment.status = 'refunded'
            else:
                paypal_payment.status = 'partially_refunded'

            paypal_payment.save()

            # Update related Transaction
            if paypal_payment.transaction:
                txn = paypal_payment.transaction
                txn.status = 'refunded'
                txn.save()

                # Reverse commissions
                from apps.payments.tasks import reverse_transaction_commissions
                reverse_transaction_commissions.delay(str(txn.id))

            logger.info(f"Updated refund for capture {capture_id}")

        except Exception as e:
            logger.error(f"Error handling payment capture refunded: {str(e)}", exc_info=True)
            raise

    @staticmethod
    @transaction.atomic
    def handle_payment_capture_reversed(event_data: Dict[str, Any]):
        """Handle PAYMENT.CAPTURE.REVERSED event (dispute/chargeback)"""
        resource = event_data.get('resource', {})
        capture_id = resource.get('id')

        logger.warning(f"Payment capture reversed (chargeback): {capture_id}")

        try:
            paypal_payment = PayPalPayment.objects.select_for_update().filter(
                paypal_capture_id=capture_id
            ).first()

            if not paypal_payment:
                logger.warning(f"PayPalPayment not found for capture {capture_id}")
                return

            paypal_payment.status = 'refunded'
            paypal_payment.refund_reason = 'Chargeback/Dispute'
            paypal_payment.save()

            # Update related Transaction
            if paypal_payment.transaction:
                txn = paypal_payment.transaction
                txn.status = 'disputed'
                txn.save()

                # Send alert to admin
                from apps.payments.tasks import send_dispute_alert
                send_dispute_alert.delay(str(paypal_payment.id), resource, 'paypal')

        except Exception as e:
            logger.error(f"Error handling payment capture reversed: {str(e)}", exc_info=True)
            raise

    @staticmethod
    def handle_payment_capture_pending(event_data: Dict[str, Any]):
        """Handle PAYMENT.CAPTURE.PENDING event"""
        resource = event_data.get('resource', {})
        capture_id = resource.get('id')

        logger.info(f"Payment capture pending: {capture_id}")
        # Usually no action needed, just logging

    @staticmethod
    def handle_order_approved(event_data: Dict[str, Any]):
        """Handle CHECKOUT.ORDER.APPROVED event"""
        resource = event_data.get('resource', {})
        order_id = resource.get('id')

        logger.info(f"Order approved: {order_id}")

        try:
            paypal_payment = PayPalPayment.objects.filter(paypal_order_id=order_id).first()

            if paypal_payment:
                paypal_payment.status = 'approved'
                paypal_payment.save()

        except Exception as e:
            logger.error(f"Error handling order approved: {str(e)}", exc_info=True)

    @staticmethod
    @transaction.atomic
    def handle_order_completed(event_data: Dict[str, Any]):
        """Handle CHECKOUT.ORDER.COMPLETED event"""
        resource = event_data.get('resource', {})
        order_id = resource.get('id')

        logger.info(f"Order completed: {order_id}")

        try:
            paypal_payment = PayPalPayment.objects.select_for_update().filter(
                paypal_order_id=order_id
            ).first()

            if paypal_payment and paypal_payment.status != 'completed':
                # Extract capture details
                purchase_units = resource.get('purchase_units', [])
                if purchase_units and purchase_units[0].get('payments'):
                    captures = purchase_units[0]['payments'].get('captures', [])
                    if captures:
                        capture = captures[0]
                        paypal_payment.paypal_capture_id = capture.get('id', '')

                paypal_payment.status = 'completed'
                paypal_payment.completed_at = timezone.now()
                paypal_payment.save()

        except Exception as e:
            logger.error(f"Error handling order completed: {str(e)}", exc_info=True)

    # ==================== SUBSCRIPTION EVENT HANDLERS ====================

    @staticmethod
    @transaction.atomic
    def handle_subscription_created(event_data: Dict[str, Any]):
        """Handle BILLING.SUBSCRIPTION.CREATED event"""
        resource = event_data.get('resource', {})
        subscription_id = resource.get('id')

        logger.info(f"Subscription created: {subscription_id}")

        # Usually created from our side, update if exists
        try:
            paypal_sub = PayPalSubscription.objects.filter(
                paypal_subscription_id=subscription_id
            ).first()

            if paypal_sub:
                paypal_sub.status = resource.get('status', '').lower()
                paypal_sub.save()

        except Exception as e:
            logger.error(f"Error handling subscription created: {str(e)}", exc_info=True)

    @staticmethod
    @transaction.atomic
    def handle_subscription_activated(event_data: Dict[str, Any]):
        """Handle BILLING.SUBSCRIPTION.ACTIVATED event"""
        resource = event_data.get('resource', {})
        subscription_id = resource.get('id')

        logger.info(f"Subscription activated: {subscription_id}")

        try:
            paypal_sub = PayPalSubscription.objects.select_for_update().filter(
                paypal_subscription_id=subscription_id
            ).first()

            if not paypal_sub:
                logger.warning(f"PayPalSubscription not found for {subscription_id}")
                return

            paypal_sub.status = 'active'

            # Update billing times
            if resource.get('start_time'):
                paypal_sub.start_time = datetime.fromisoformat(
                    resource['start_time'].replace('Z', '+00:00')
                )

            if resource.get('billing_info', {}).get('next_billing_time'):
                paypal_sub.next_billing_time = datetime.fromisoformat(
                    resource['billing_info']['next_billing_time'].replace('Z', '+00:00')
                )

            paypal_sub.save()

            # Update related Subscription model
            if paypal_sub.subscription:
                sub = paypal_sub.subscription
                sub.status = 'active'
                sub.save()

            logger.info(f"Activated subscription {subscription_id}")

        except Exception as e:
            logger.error(f"Error handling subscription activated: {str(e)}", exc_info=True)
            raise

    @staticmethod
    @transaction.atomic
    def handle_subscription_updated(event_data: Dict[str, Any]):
        """Handle BILLING.SUBSCRIPTION.UPDATED event"""
        resource = event_data.get('resource', {})
        subscription_id = resource.get('id')

        logger.info(f"Subscription updated: {subscription_id}")

        try:
            paypal_sub = PayPalSubscription.objects.select_for_update().filter(
                paypal_subscription_id=subscription_id
            ).first()

            if not paypal_sub:
                logger.warning(f"PayPalSubscription not found for {subscription_id}")
                return

            paypal_sub.status = resource.get('status', '').lower()

            if resource.get('billing_info', {}).get('next_billing_time'):
                paypal_sub.next_billing_time = datetime.fromisoformat(
                    resource['billing_info']['next_billing_time'].replace('Z', '+00:00')
                )

            paypal_sub.save()

        except Exception as e:
            logger.error(f"Error handling subscription updated: {str(e)}", exc_info=True)

    @staticmethod
    @transaction.atomic
    def handle_subscription_cancelled(event_data: Dict[str, Any]):
        """Handle BILLING.SUBSCRIPTION.CANCELLED event"""
        resource = event_data.get('resource', {})
        subscription_id = resource.get('id')

        logger.info(f"Subscription cancelled: {subscription_id}")

        try:
            paypal_sub = PayPalSubscription.objects.select_for_update().filter(
                paypal_subscription_id=subscription_id
            ).first()

            if not paypal_sub:
                logger.warning(f"PayPalSubscription not found for {subscription_id}")
                return

            paypal_sub.status = 'cancelled'
            paypal_sub.save()

            # Update related Subscription model
            if paypal_sub.subscription:
                sub = paypal_sub.subscription
                sub.status = 'cancelled'
                sub.cancelled_at = timezone.now()
                sub.save()

            logger.info(f"Cancelled subscription {subscription_id}")

        except Exception as e:
            logger.error(f"Error handling subscription cancelled: {str(e)}", exc_info=True)
            raise

    @staticmethod
    @transaction.atomic
    def handle_subscription_suspended(event_data: Dict[str, Any]):
        """Handle BILLING.SUBSCRIPTION.SUSPENDED event"""
        resource = event_data.get('resource', {})
        subscription_id = resource.get('id')

        logger.warning(f"Subscription suspended: {subscription_id}")

        try:
            paypal_sub = PayPalSubscription.objects.select_for_update().filter(
                paypal_subscription_id=subscription_id
            ).first()

            if not paypal_sub:
                logger.warning(f"PayPalSubscription not found for {subscription_id}")
                return

            paypal_sub.status = 'suspended'
            paypal_sub.save()

            # Update related Subscription model
            if paypal_sub.subscription:
                sub = paypal_sub.subscription
                sub.status = 'suspended'
                sub.save()

            logger.info(f"Suspended subscription {subscription_id}")

        except Exception as e:
            logger.error(f"Error handling subscription suspended: {str(e)}", exc_info=True)
            raise

    @staticmethod
    @transaction.atomic
    def handle_subscription_expired(event_data: Dict[str, Any]):
        """Handle BILLING.SUBSCRIPTION.EXPIRED event"""
        resource = event_data.get('resource', {})
        subscription_id = resource.get('id')

        logger.info(f"Subscription expired: {subscription_id}")

        try:
            paypal_sub = PayPalSubscription.objects.select_for_update().filter(
                paypal_subscription_id=subscription_id
            ).first()

            if not paypal_sub:
                logger.warning(f"PayPalSubscription not found for {subscription_id}")
                return

            paypal_sub.status = 'expired'
            paypal_sub.save()

            # Update related Subscription model
            if paypal_sub.subscription:
                sub = paypal_sub.subscription
                sub.status = 'expired'
                sub.end_date = timezone.now()
                sub.save()

        except Exception as e:
            logger.error(f"Error handling subscription expired: {str(e)}", exc_info=True)

    @staticmethod
    @transaction.atomic
    def handle_subscription_payment_failed(event_data: Dict[str, Any]):
        """Handle BILLING.SUBSCRIPTION.PAYMENT.FAILED event"""
        resource = event_data.get('resource', {})
        subscription_id = resource.get('id')

        logger.warning(f"Subscription payment failed: {subscription_id}")

        try:
            paypal_sub = PayPalSubscription.objects.select_for_update().filter(
                paypal_subscription_id=subscription_id
            ).first()

            if not paypal_sub:
                logger.warning(f"PayPalSubscription not found for {subscription_id}")
                return

            paypal_sub.failed_payment_count += 1
            paypal_sub.save()

            # Update related Subscription and trigger dunning
            if paypal_sub.subscription:
                sub = paypal_sub.subscription
                sub.increment_dunning_level()
                sub.save()

                # Send dunning email
                from apps.payments.tasks import send_dunning_email
                send_dunning_email.delay(str(sub.id), sub.dunning_level)

            logger.info(f"Handled payment failure for subscription {subscription_id}")

        except Exception as e:
            logger.error(f"Error handling subscription payment failed: {str(e)}", exc_info=True)
            raise

    # ==================== PAYOUT EVENT HANDLERS ====================

    @staticmethod
    @transaction.atomic
    def handle_payout_item_succeeded(event_data: Dict[str, Any]):
        """Handle PAYMENT.PAYOUTS-ITEM.SUCCEEDED event"""
        resource = event_data.get('resource', {})
        payout_item_id = resource.get('payout_item_id')
        payout_batch_id = resource.get('payout_batch_id')

        logger.info(f"Payout item succeeded: {payout_item_id}")

        try:
            paypal_payout = PayPalPayout.objects.select_for_update().filter(
                paypal_payout_item_id=payout_item_id
            ).first()

            if not paypal_payout:
                logger.warning(f"PayPalPayout not found for item {payout_item_id}")
                return

            paypal_payout.status = 'success'
            paypal_payout.processed_at = timezone.now()
            paypal_payout.transaction_status = resource.get('transaction_status', '')

            # Extract fee
            if resource.get('payout_item_fee'):
                fee_value = resource['payout_item_fee'].get('value', '0')
                paypal_payout.paypal_fee = Decimal(fee_value)

            paypal_payout.save()

            # Update related CommissionPayment
            if paypal_payout.commission_payment:
                commission_payment = paypal_payout.commission_payment
                commission_payment.status = 'completed'
                commission_payment.completed_at = timezone.now()
                commission_payment.save()

                # Send confirmation to agent
                from apps.payments.tasks import send_payout_confirmation
                send_payout_confirmation.delay(str(commission_payment.id), 'paypal')

            logger.info(f"Updated payout item {payout_item_id} to success")

        except Exception as e:
            logger.error(f"Error handling payout item succeeded: {str(e)}", exc_info=True)
            raise

    @staticmethod
    @transaction.atomic
    def handle_payout_item_failed(event_data: Dict[str, Any]):
        """Handle PAYMENT.PAYOUTS-ITEM.FAILED event"""
        resource = event_data.get('resource', {})
        payout_item_id = resource.get('payout_item_id')

        logger.error(f"Payout item failed: {payout_item_id}")

        try:
            paypal_payout = PayPalPayout.objects.select_for_update().filter(
                paypal_payout_item_id=payout_item_id
            ).first()

            if not paypal_payout:
                logger.warning(f"PayPalPayout not found for item {payout_item_id}")
                return

            paypal_payout.status = 'failed'
            paypal_payout.error_code = resource.get('errors', [{}])[0].get('name', '')
            paypal_payout.error_message = resource.get('errors', [{}])[0].get('message', '')
            paypal_payout.save()

            # Update related CommissionPayment
            if paypal_payout.commission_payment:
                commission_payment = paypal_payout.commission_payment
                commission_payment.status = 'failed'
                commission_payment.save()

                # Send alert to admin
                from apps.payments.tasks import send_payout_failure_alert
                send_payout_failure_alert.delay(str(commission_payment.id), 'paypal')

            logger.info(f"Updated payout item {payout_item_id} to failed")

        except Exception as e:
            logger.error(f"Error handling payout item failed: {str(e)}", exc_info=True)
            raise

    @staticmethod
    @transaction.atomic
    def handle_payout_item_denied(event_data: Dict[str, Any]):
        """Handle PAYMENT.PAYOUTS-ITEM.DENIED event"""
        resource = event_data.get('resource', {})
        payout_item_id = resource.get('payout_item_id')

        logger.error(f"Payout item denied: {payout_item_id}")

        try:
            paypal_payout = PayPalPayout.objects.select_for_update().filter(
                paypal_payout_item_id=payout_item_id
            ).first()

            if paypal_payout:
                paypal_payout.status = 'denied'
                paypal_payout.error_message = 'Payout denied by PayPal'
                paypal_payout.save()

                if paypal_payout.commission_payment:
                    paypal_payout.commission_payment.status = 'failed'
                    paypal_payout.commission_payment.save()

        except Exception as e:
            logger.error(f"Error handling payout item denied: {str(e)}", exc_info=True)

    @staticmethod
    @transaction.atomic
    def handle_payout_item_blocked(event_data: Dict[str, Any]):
        """Handle PAYMENT.PAYOUTS-ITEM.BLOCKED event"""
        resource = event_data.get('resource', {})
        payout_item_id = resource.get('payout_item_id')

        logger.error(f"Payout item blocked: {payout_item_id}")

        try:
            paypal_payout = PayPalPayout.objects.select_for_update().filter(
                paypal_payout_item_id=payout_item_id
            ).first()

            if paypal_payout:
                paypal_payout.status = 'blocked'
                paypal_payout.error_message = 'Payout blocked by PayPal'
                paypal_payout.save()

        except Exception as e:
            logger.error(f"Error handling payout item blocked: {str(e)}", exc_info=True)

    @staticmethod
    @transaction.atomic
    def handle_payout_item_refunded(event_data: Dict[str, Any]):
        """Handle PAYMENT.PAYOUTS-ITEM.REFUNDED event"""
        resource = event_data.get('resource', {})
        payout_item_id = resource.get('payout_item_id')

        logger.warning(f"Payout item refunded: {payout_item_id}")

        try:
            paypal_payout = PayPalPayout.objects.select_for_update().filter(
                paypal_payout_item_id=payout_item_id
            ).first()

            if paypal_payout:
                paypal_payout.status = 'refunded'
                paypal_payout.save()

                if paypal_payout.commission_payment:
                    paypal_payout.commission_payment.status = 'failed'
                    paypal_payout.commission_payment.save()

        except Exception as e:
            logger.error(f"Error handling payout item refunded: {str(e)}", exc_info=True)

    @staticmethod
    @transaction.atomic
    def handle_payout_item_returned(event_data: Dict[str, Any]):
        """Handle PAYMENT.PAYOUTS-ITEM.RETURNED event"""
        resource = event_data.get('resource', {})
        payout_item_id = resource.get('payout_item_id')

        logger.warning(f"Payout item returned: {payout_item_id}")

        try:
            paypal_payout = PayPalPayout.objects.select_for_update().filter(
                paypal_payout_item_id=payout_item_id
            ).first()

            if paypal_payout:
                paypal_payout.status = 'returned'
                paypal_payout.error_message = 'Payout returned - recipient may not have PayPal account'
                paypal_payout.save()

                if paypal_payout.commission_payment:
                    paypal_payout.commission_payment.status = 'failed'
                    paypal_payout.commission_payment.save()

        except Exception as e:
            logger.error(f"Error handling payout item returned: {str(e)}", exc_info=True)

    @staticmethod
    @transaction.atomic
    def handle_payout_item_cancelled(event_data: Dict[str, Any]):
        """Handle PAYMENT.PAYOUTS-ITEM.CANCELLED event"""
        resource = event_data.get('resource', {})
        payout_item_id = resource.get('payout_item_id')

        logger.info(f"Payout item cancelled: {payout_item_id}")

        try:
            paypal_payout = PayPalPayout.objects.select_for_update().filter(
                paypal_payout_item_id=payout_item_id
            ).first()

            if paypal_payout:
                paypal_payout.status = 'cancelled'
                paypal_payout.save()

                if paypal_payout.commission_payment:
                    paypal_payout.commission_payment.status = 'cancelled'
                    paypal_payout.commission_payment.save()

        except Exception as e:
            logger.error(f"Error handling payout item cancelled: {str(e)}", exc_info=True)
