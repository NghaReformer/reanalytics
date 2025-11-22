"""
Transaction processing Celery tasks

This module handles all transaction-related background tasks including:
- Processing payment webhooks
- Transaction reconciliation
- Customer lifetime value updates
- Failed transaction handling
"""

import logging
from decimal import Decimal
from typing import Dict, Optional
from datetime import timedelta

from celery import shared_task
from django.db import transaction as db_transaction
from django.db.models import Sum, F, Q
from django.utils import timezone

from apps.transactions.models import Transaction
from apps.customers.models import Customer

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    max_retries=5,
    default_retry_delay=60,
    time_limit=300,
    soft_time_limit=270,
    queue='critical'
)
def process_transaction_webhook(
    self,
    transaction_id: str,
    webhook_data: Dict
) -> dict:
    """
    Process payment gateway webhook for a transaction.

    This task:
    1. Updates transaction status based on webhook
    2. Triggers commission calculation if completed
    3. Sends confirmation email
    4. Updates customer lifetime value

    Args:
        transaction_id: UUID of the transaction
        webhook_data: Webhook payload from payment gateway

    Returns:
        dict: Processing result
    """
    try:
        with db_transaction.atomic():
            # Lock transaction to prevent concurrent updates
            try:
                transaction = Transaction.objects.select_for_update(nowait=True).get(
                    pk=transaction_id
                )
            except Transaction.DoesNotExist:
                logger.error(f"Transaction {transaction_id} not found")
                return {'success': False, 'error': 'Transaction not found'}
            except Exception as e:
                logger.warning(f"Failed to acquire lock for transaction {transaction_id}: {e}")
                raise self.retry(exc=e, countdown=30)

            # Extract webhook data
            webhook_status = webhook_data.get('status', '').lower()
            gateway_transaction_id = webhook_data.get('transaction_id', '')
            gateway_fee = webhook_data.get('fee', 0)

            # Map webhook status to transaction status
            status_mapping = {
                'succeeded': 'completed',
                'completed': 'completed',
                'success': 'completed',
                'paid': 'completed',
                'failed': 'failed',
                'declined': 'failed',
                'refunded': 'refunded',
                'disputed': 'disputed',
                'chargeback': 'disputed',
            }

            new_status = status_mapping.get(webhook_status, transaction.status)

            # Update transaction
            old_status = transaction.status
            transaction.status = new_status

            if gateway_transaction_id:
                transaction.gateway_transaction_id = gateway_transaction_id

            if gateway_fee:
                transaction.gateway_fee = Decimal(str(gateway_fee))

            if new_status == 'completed' and old_status != 'completed':
                transaction.completed_at = timezone.now()

            # Store webhook data in metadata
            if 'webhook_history' not in transaction.metadata:
                transaction.metadata['webhook_history'] = []

            transaction.metadata['webhook_history'].append({
                'timestamp': timezone.now().isoformat(),
                'status': webhook_status,
                'data': webhook_data,
            })

            transaction.save()

            logger.info(
                f"Updated transaction {transaction.transaction_number} from {old_status} to {new_status}"
            )

        # Post-processing based on status
        if new_status == 'completed' and old_status != 'completed':
            # Calculate commissions
            from apps.commissions.tasks import calculate_transaction_commissions
            calculate_transaction_commissions.delay(str(transaction.id))

            # Send confirmation email
            send_transaction_confirmation.delay(str(transaction.id))

            # Update customer lifetime value
            update_customer_lifetime_value.delay(str(transaction.customer.id))

        elif new_status == 'failed':
            # Handle failed transaction
            handle_failed_transaction.delay(str(transaction.id))

        return {
            'success': True,
            'transaction_id': str(transaction.id),
            'transaction_number': transaction.transaction_number,
            'old_status': old_status,
            'new_status': new_status,
        }

    except Exception as e:
        logger.exception(f"Error processing webhook for transaction {transaction_id}: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))

        return {
            'success': False,
            'error': str(e),
            'transaction_id': str(transaction_id),
        }


@shared_task(
    bind=True,
    max_retries=2,
    time_limit=1800,
    soft_time_limit=1770
)
def reconcile_transactions(self) -> dict:
    """
    Daily transaction reconciliation task.

    This task:
    1. Gets transactions in pending status > 24 hours
    2. Checks status with payment gateway
    3. Updates transaction status
    4. Flags discrepancies

    Returns:
        dict: Reconciliation summary
    """
    try:
        cutoff_time = timezone.now() - timedelta(hours=24)

        # Get stale pending transactions
        stale_transactions = Transaction.objects.filter(
            status='pending',
            created_at__lt=cutoff_time
        ).select_related('customer')

        reconciled_count = 0
        updated_count = 0
        failed_count = 0
        results = []

        for transaction in stale_transactions:
            try:
                # TODO: Implement actual payment gateway status check
                # For now, we'll mark very old transactions as failed

                if transaction.created_at < timezone.now() - timedelta(days=7):
                    with db_transaction.atomic():
                        transaction.status = 'failed'
                        transaction.metadata['reconciliation'] = {
                            'timestamp': timezone.now().isoformat(),
                            'reason': 'Auto-failed after 7 days pending',
                        }
                        transaction.save()

                        logger.info(f"Auto-failed stale transaction {transaction.transaction_number}")
                        updated_count += 1

                results.append({
                    'transaction_id': str(transaction.id),
                    'transaction_number': transaction.transaction_number,
                    'age_hours': (timezone.now() - transaction.created_at).total_seconds() / 3600,
                    'action': 'failed' if transaction.status == 'failed' else 'checked',
                })

                reconciled_count += 1

            except Exception as e:
                logger.error(f"Error reconciling transaction {transaction.id}: {e}")
                failed_count += 1

        return {
            'success': True,
            'reconciled_count': reconciled_count,
            'updated_count': updated_count,
            'failed_count': failed_count,
            'results': results,
        }

    except Exception as e:
        logger.exception(f"Error reconciling transactions: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
        }


@shared_task(
    bind=True,
    max_retries=3,
    time_limit=180,
    soft_time_limit=150
)
def update_customer_lifetime_value(self, customer_id: str) -> dict:
    """
    Update customer lifetime value after a completed transaction.

    Args:
        customer_id: UUID of the customer

    Returns:
        dict: Update result
    """
    try:
        customer = Customer.objects.get(pk=customer_id)

        # Calculate total revenue from completed transactions
        total_revenue = Transaction.objects.filter(
            customer=customer,
            status='completed'
        ).aggregate(
            total=Sum('total_amount')
        )['total'] or Decimal('0.00')

        # Update customer
        customer.lifetime_value = total_revenue
        customer.save(update_fields=['lifetime_value', 'updated_at'])

        logger.info(f"Updated lifetime value for customer {customer.id}: {total_revenue}")

        return {
            'success': True,
            'customer_id': str(customer.id),
            'lifetime_value': float(total_revenue),
        }

    except Customer.DoesNotExist:
        logger.error(f"Customer {customer_id} not found")
        return {'success': False, 'error': 'Customer not found'}

    except Exception as e:
        logger.exception(f"Error updating customer lifetime value {customer_id}: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=180)

        return {
            'success': False,
            'error': str(e),
            'customer_id': str(customer_id),
        }


@shared_task(queue='low')
def send_transaction_confirmation(transaction_id: str) -> dict:
    """
    Send transaction confirmation email to customer.

    Args:
        transaction_id: UUID of the transaction

    Returns:
        dict: Email send result
    """
    try:
        from apps.users.tasks import send_email_task

        transaction = Transaction.objects.select_related(
            'customer', 'product', 'subscription'
        ).get(pk=transaction_id)

        # Determine if this is a subscription or one-time purchase
        is_subscription = transaction.subscription is not None

        context = {
            'customer_name': transaction.customer.get_full_name(),
            'transaction_number': transaction.transaction_number,
            'transaction_date': transaction.completed_at.strftime('%Y-%m-%d') if transaction.completed_at else timezone.now().strftime('%Y-%m-%d'),
            'amount': transaction.total_amount,
            'currency': transaction.currency,
            'is_subscription': is_subscription,
            'product_name': transaction.product.name if transaction.product else '',
            'subscription_number': transaction.subscription.subscription_number if transaction.subscription else '',
            'invoice_url': transaction.invoice_url,
        }

        template = 'emails/transaction_confirmation_subscription.html' if is_subscription else 'emails/transaction_confirmation.html'

        send_email_task.delay(
            to_email=transaction.customer.email,
            subject=f'Payment Confirmation - {transaction.transaction_number}',
            template=template,
            context=context
        )

        logger.info(f"Sent transaction confirmation for {transaction.transaction_number}")

        return {'success': True, 'transaction_id': str(transaction.id)}

    except Exception as e:
        logger.error(f"Error sending transaction confirmation {transaction_id}: {e}")
        return {'success': False, 'error': str(e)}


@shared_task(
    bind=True,
    max_retries=3,
    time_limit=300,
    soft_time_limit=270
)
def handle_failed_transaction(self, transaction_id: str) -> dict:
    """
    Handle failed transaction processing.

    This task:
    1. Sends notification to customer
    2. Updates related records
    3. Logs failure for analysis

    Args:
        transaction_id: UUID of the transaction

    Returns:
        dict: Handling result
    """
    try:
        transaction = Transaction.objects.select_related('customer', 'subscription').get(
            pk=transaction_id
        )

        # Send failure notification
        from apps.users.tasks import send_email_task

        context = {
            'customer_name': transaction.customer.get_full_name(),
            'transaction_number': transaction.transaction_number,
            'amount': transaction.total_amount,
            'currency': transaction.currency,
            'failed_date': timezone.now().strftime('%Y-%m-%d'),
        }

        send_email_task.delay(
            to_email=transaction.customer.email,
            subject='Payment Failed',
            template='emails/transaction_failed.html',
            context=context
        )

        # If this is a subscription transaction, trigger dunning workflow
        if transaction.subscription:
            from apps.subscriptions.tasks import handle_failed_subscription_payment
            handle_failed_subscription_payment.delay(
                str(transaction.subscription.id),
                str(transaction.id)
            )

        logger.info(f"Handled failed transaction {transaction.transaction_number}")

        return {
            'success': True,
            'transaction_id': str(transaction.id),
            'transaction_number': transaction.transaction_number,
        }

    except Exception as e:
        logger.exception(f"Error handling failed transaction {transaction_id}: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=180)

        return {
            'success': False,
            'error': str(e),
            'transaction_id': str(transaction_id),
        }


@shared_task(
    bind=True,
    max_retries=3,
    time_limit=600,
    soft_time_limit=570
)
def process_refund(
    self,
    transaction_id: str,
    refund_amount: Optional[Decimal] = None,
    reason: str = ''
) -> dict:
    """
    Process a transaction refund.

    Args:
        transaction_id: UUID of the transaction to refund
        refund_amount: Amount to refund (None = full refund)
        reason: Refund reason

    Returns:
        dict: Refund processing result
    """
    try:
        with db_transaction.atomic():
            transaction = Transaction.objects.select_for_update().get(pk=transaction_id)

            # Validate transaction can be refunded
            if transaction.status == 'refunded':
                logger.warning(f"Transaction {transaction.transaction_number} already refunded")
                return {'success': False, 'error': 'Transaction already refunded'}

            if transaction.status != 'completed':
                logger.warning(f"Transaction {transaction.transaction_number} not completed")
                return {'success': False, 'error': 'Only completed transactions can be refunded'}

            # Determine refund amount
            if refund_amount is None:
                refund_amount = transaction.total_amount
            else:
                refund_amount = Decimal(str(refund_amount))

            if refund_amount > transaction.total_amount:
                return {'success': False, 'error': 'Refund amount exceeds transaction amount'}

            # TODO: Process actual refund through payment gateway

            # Create refund transaction
            refund_transaction = Transaction.objects.create(
                transaction_number=f"REF-{transaction.transaction_number}",
                customer=transaction.customer,
                user=transaction.user,
                subscription=transaction.subscription,
                product=transaction.product,
                transaction_type='refund',
                status='completed',
                currency=transaction.currency,
                subtotal=-refund_amount,
                tax_amount=Decimal('0.00'),
                discount_amount=Decimal('0.00'),
                total_amount=-refund_amount,
                net_amount=-refund_amount,
                payment_method=transaction.payment_method,
                payment_gateway=transaction.payment_gateway,
                referred_by_agent=transaction.referred_by_agent,
                completed_at=timezone.now(),
                metadata={
                    'original_transaction_id': str(transaction.id),
                    'original_transaction_number': transaction.transaction_number,
                    'refund_reason': reason,
                    'refund_amount': str(refund_amount),
                }
            )

            # Update original transaction
            transaction.status = 'refunded'
            transaction.metadata['refund'] = {
                'refund_transaction_id': str(refund_transaction.id),
                'refund_amount': str(refund_amount),
                'refund_reason': reason,
                'refunded_at': timezone.now().isoformat(),
            }
            transaction.save()

            logger.info(
                f"Processed refund for transaction {transaction.transaction_number}: "
                f"{refund_amount} {transaction.currency}"
            )

        # Send refund confirmation email
        from apps.users.tasks import send_email_task

        context = {
            'customer_name': transaction.customer.get_full_name(),
            'transaction_number': transaction.transaction_number,
            'refund_amount': refund_amount,
            'currency': transaction.currency,
            'refund_date': timezone.now().strftime('%Y-%m-%d'),
            'reason': reason,
        }

        send_email_task.delay(
            to_email=transaction.customer.email,
            subject=f'Refund Processed - {transaction.transaction_number}',
            template='emails/refund_confirmation.html',
            context=context
        )

        # Update customer lifetime value
        update_customer_lifetime_value.delay(str(transaction.customer.id))

        return {
            'success': True,
            'transaction_id': str(transaction.id),
            'refund_transaction_id': str(refund_transaction.id),
            'refund_amount': float(refund_amount),
        }

    except Exception as e:
        logger.exception(f"Error processing refund for transaction {transaction_id}: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
            'transaction_id': str(transaction_id),
        }
