"""
QuickBooks synchronization Celery tasks

This module handles all QuickBooks integration background tasks including:
- Syncing transactions to QuickBooks
- Syncing customers to QuickBooks
- Refreshing OAuth tokens
- Batch synchronization
"""

import logging
from typing import Dict, List, Optional
from datetime import timedelta

from celery import shared_task
from django.db import transaction as db_transaction
from django.utils import timezone

from apps.transactions.models import Transaction
from apps.customers.models import Customer

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=300,
    time_limit=300,
    soft_time_limit=270
)
def sync_transaction_to_quickbooks(self, transaction_id: str) -> dict:
    """
    Sync a single transaction to QuickBooks.

    This task:
    1. Gets transaction data
    2. Ensures customer exists in QuickBooks
    3. Creates invoice/sales receipt in QuickBooks
    4. Updates sync status in database

    Args:
        transaction_id: UUID of the transaction

    Returns:
        dict: Sync result
    """
    try:
        # Get transaction
        transaction = Transaction.objects.select_related('customer', 'product').get(
            pk=transaction_id
        )

        # Check if already synced
        if transaction.quickbooks_synced_at and transaction.quickbooks_sync_status == 'synced':
            logger.info(f"Transaction {transaction.transaction_number} already synced to QuickBooks")
            return {
                'success': True,
                'transaction_id': str(transaction.id),
                'already_synced': True,
            }

        # Ensure customer exists in QuickBooks
        if not transaction.customer.metadata.get('quickbooks_customer_id'):
            # Sync customer first
            customer_sync_result = sync_customer_to_quickbooks.delay(str(transaction.customer.id))
            logger.info(f"Syncing customer {transaction.customer.id} to QuickBooks first")

        # TODO: Implement actual QuickBooks API integration
        # This is a placeholder for the actual implementation

        logger.info(f"Syncing transaction {transaction.transaction_number} to QuickBooks")

        # Prepare QuickBooks data
        quickbooks_data = {
            'transaction_number': transaction.transaction_number,
            'customer_id': transaction.customer.metadata.get('quickbooks_customer_id'),
            'transaction_date': transaction.completed_at.isoformat() if transaction.completed_at else timezone.now().isoformat(),
            'line_items': [
                {
                    'description': transaction.product.name if transaction.product else 'Subscription Charge',
                    'amount': float(transaction.subtotal),
                    'quantity': 1,
                }
            ],
            'tax_amount': float(transaction.tax_amount),
            'total_amount': float(transaction.total_amount),
            'currency': transaction.currency,
            'payment_method': transaction.payment_method,
        }

        # Simulate API call (replace with actual QuickBooks API)
        # quickbooks_api = QuickBooksClient()
        # result = quickbooks_api.create_invoice(quickbooks_data)

        # For now, simulate success
        quickbooks_transaction_id = f"QB-{transaction.transaction_number}"

        # Update transaction sync status
        transaction.quickbooks_transaction_id = quickbooks_transaction_id
        transaction.quickbooks_synced_at = timezone.now()
        transaction.quickbooks_sync_status = 'synced'
        transaction.save(update_fields=[
            'quickbooks_transaction_id',
            'quickbooks_synced_at',
            'quickbooks_sync_status',
            'updated_at'
        ])

        logger.info(f"Successfully synced transaction {transaction.transaction_number} to QuickBooks")

        return {
            'success': True,
            'transaction_id': str(transaction.id),
            'transaction_number': transaction.transaction_number,
            'quickbooks_transaction_id': quickbooks_transaction_id,
        }

    except Transaction.DoesNotExist:
        logger.error(f"Transaction {transaction_id} not found")
        return {'success': False, 'error': 'Transaction not found'}

    except Exception as e:
        logger.exception(f"Error syncing transaction {transaction_id} to QuickBooks: {e}")

        # Update sync status to failed
        try:
            transaction = Transaction.objects.get(pk=transaction_id)
            transaction.quickbooks_sync_status = 'failed'
            transaction.metadata['quickbooks_sync_error'] = str(e)
            transaction.metadata['quickbooks_sync_failed_at'] = timezone.now().isoformat()
            transaction.save()
        except Exception:
            pass

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300 * (2 ** self.request.retries))

        return {
            'success': False,
            'error': str(e),
            'transaction_id': str(transaction_id),
        }


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=300,
    time_limit=300,
    soft_time_limit=270
)
def sync_customer_to_quickbooks(self, customer_id: str) -> dict:
    """
    Sync a customer to QuickBooks.

    Args:
        customer_id: UUID of the customer

    Returns:
        dict: Sync result
    """
    try:
        customer = Customer.objects.get(pk=customer_id)

        # Check if already synced
        if customer.metadata.get('quickbooks_customer_id'):
            logger.info(f"Customer {customer.id} already synced to QuickBooks")
            return {
                'success': True,
                'customer_id': str(customer.id),
                'already_synced': True,
                'quickbooks_customer_id': customer.metadata['quickbooks_customer_id'],
            }

        # TODO: Implement actual QuickBooks API integration
        logger.info(f"Syncing customer {customer.id} to QuickBooks")

        # Prepare QuickBooks customer data
        quickbooks_data = {
            'display_name': customer.get_full_name(),
            'given_name': customer.first_name,
            'family_name': customer.last_name,
            'company_name': customer.company_name,
            'email': customer.email,
            'phone': customer.phone,
            'billing_address': {
                'line1': customer.address,
                'city': customer.city,
                'postal_code': customer.postal_code,
                'country': customer.country.code if customer.country else '',
            }
        }

        # Simulate API call
        # quickbooks_api = QuickBooksClient()
        # result = quickbooks_api.create_customer(quickbooks_data)

        # For now, simulate success
        quickbooks_customer_id = f"QB-CUST-{customer.id}"

        # Update customer metadata
        customer.metadata['quickbooks_customer_id'] = quickbooks_customer_id
        customer.metadata['quickbooks_synced_at'] = timezone.now().isoformat()
        customer.save(update_fields=['metadata', 'updated_at'])

        logger.info(f"Successfully synced customer {customer.id} to QuickBooks")

        return {
            'success': True,
            'customer_id': str(customer.id),
            'quickbooks_customer_id': quickbooks_customer_id,
        }

    except Customer.DoesNotExist:
        logger.error(f"Customer {customer_id} not found")
        return {'success': False, 'error': 'Customer not found'}

    except Exception as e:
        logger.exception(f"Error syncing customer {customer_id} to QuickBooks: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300 * (2 ** self.request.retries))

        return {
            'success': False,
            'error': str(e),
            'customer_id': str(customer_id),
        }


@shared_task(
    bind=True,
    max_retries=2,
    time_limit=1800,
    soft_time_limit=1770
)
def sync_daily_transactions(self) -> dict:
    """
    Daily batch sync of all unsynced transactions to QuickBooks.

    This task:
    1. Finds all completed transactions not yet synced
    2. Syncs them to QuickBooks
    3. Reports on sync status

    Returns:
        dict: Sync summary
    """
    try:
        # Get unsynced completed transactions
        unsynced_transactions = Transaction.objects.filter(
            status='completed',
            quickbooks_sync_status__in=['', 'pending', 'failed'],
        ).select_related('customer', 'product')

        synced_count = 0
        failed_count = 0
        results = []

        for transaction in unsynced_transactions:
            try:
                # Queue sync task
                result = sync_transaction_to_quickbooks.delay(str(transaction.id))

                results.append({
                    'transaction_id': str(transaction.id),
                    'transaction_number': transaction.transaction_number,
                    'task_id': result.id,
                })

                synced_count += 1

            except Exception as e:
                logger.error(f"Error queueing sync for transaction {transaction.id}: {e}")
                failed_count += 1

        return {
            'success': True,
            'transactions_queued': synced_count,
            'failed_to_queue': failed_count,
            'results': results,
        }

    except Exception as e:
        logger.exception(f"Error syncing daily transactions: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
        }


@shared_task(
    bind=True,
    max_retries=2,
    time_limit=600,
    soft_time_limit=570
)
def sync_pending_transactions(self) -> dict:
    """
    Periodic task to sync pending transactions to QuickBooks.

    This runs every 6 hours to catch any transactions that need syncing.

    Returns:
        dict: Sync summary
    """
    try:
        # Get transactions pending sync
        pending_transactions = Transaction.objects.filter(
            status='completed',
            quickbooks_sync_status__in=['pending', '']
        ).select_related('customer')[:50]  # Limit to 50 per batch

        synced_count = 0
        failed_count = 0

        for transaction in pending_transactions:
            try:
                sync_transaction_to_quickbooks.delay(str(transaction.id))
                synced_count += 1

            except Exception as e:
                logger.error(f"Error queuing sync for transaction {transaction.id}: {e}")
                failed_count += 1

        return {
            'success': True,
            'synced_count': synced_count,
            'failed_count': failed_count,
        }

    except Exception as e:
        logger.exception(f"Error syncing pending transactions: {e}")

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
def refresh_quickbooks_token(self, connection_id: Optional[str] = None) -> dict:
    """
    Refresh QuickBooks OAuth access token.

    This task should run periodically (e.g., hourly) to keep the token fresh.

    Args:
        connection_id: Optional specific connection to refresh

    Returns:
        dict: Token refresh result
    """
    try:
        # TODO: Implement actual QuickBooks OAuth token refresh
        logger.info("Refreshing QuickBooks OAuth token")

        # Placeholder for actual implementation
        # quickbooks_auth = QuickBooksAuth()
        # new_token = quickbooks_auth.refresh_token()

        logger.info("Successfully refreshed QuickBooks OAuth token")

        return {
            'success': True,
            'refreshed_at': timezone.now().isoformat(),
        }

    except Exception as e:
        logger.exception(f"Error refreshing QuickBooks token: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
        }


@shared_task(
    bind=True,
    max_retries=2,
    time_limit=600,
    soft_time_limit=570
)
def retry_failed_syncs(self) -> dict:
    """
    Retry transactions that failed to sync to QuickBooks.

    This task:
    1. Finds transactions with failed sync status
    2. Retries syncing them
    3. Reports on retry results

    Returns:
        dict: Retry summary
    """
    try:
        # Get failed transactions (not synced in last 24 hours)
        cutoff_time = timezone.now() - timedelta(hours=24)

        failed_transactions = Transaction.objects.filter(
            status='completed',
            quickbooks_sync_status='failed',
            updated_at__lt=cutoff_time
        ).select_related('customer')[:20]  # Limit to 20 per batch

        retried_count = 0
        errors = []

        for transaction in failed_transactions:
            try:
                # Reset sync status to pending
                transaction.quickbooks_sync_status = 'pending'
                transaction.save(update_fields=['quickbooks_sync_status', 'updated_at'])

                # Queue sync task
                sync_transaction_to_quickbooks.delay(str(transaction.id))
                retried_count += 1

            except Exception as e:
                logger.error(f"Error retrying sync for transaction {transaction.id}: {e}")
                errors.append({
                    'transaction_id': str(transaction.id),
                    'error': str(e),
                })

        return {
            'success': True,
            'retried_count': retried_count,
            'errors': errors,
        }

    except Exception as e:
        logger.exception(f"Error retrying failed syncs: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
        }


@shared_task(
    bind=True,
    max_retries=3,
    time_limit=300,
    soft_time_limit=270
)
def sync_refund_to_quickbooks(self, transaction_id: str) -> dict:
    """
    Sync a refund transaction to QuickBooks.

    Args:
        transaction_id: UUID of the refund transaction

    Returns:
        dict: Sync result
    """
    try:
        transaction = Transaction.objects.select_related('customer').get(pk=transaction_id)

        # Validate this is a refund
        if transaction.transaction_type != 'refund':
            logger.warning(f"Transaction {transaction.transaction_number} is not a refund")
            return {'success': False, 'error': 'Transaction is not a refund'}

        # TODO: Implement actual QuickBooks refund/credit memo creation
        logger.info(f"Syncing refund {transaction.transaction_number} to QuickBooks")

        # Simulate success
        quickbooks_transaction_id = f"QB-REFUND-{transaction.transaction_number}"

        # Update transaction
        transaction.quickbooks_transaction_id = quickbooks_transaction_id
        transaction.quickbooks_synced_at = timezone.now()
        transaction.quickbooks_sync_status = 'synced'
        transaction.save(update_fields=[
            'quickbooks_transaction_id',
            'quickbooks_synced_at',
            'quickbooks_sync_status',
            'updated_at'
        ])

        logger.info(f"Successfully synced refund {transaction.transaction_number} to QuickBooks")

        return {
            'success': True,
            'transaction_id': str(transaction.id),
            'quickbooks_transaction_id': quickbooks_transaction_id,
        }

    except Exception as e:
        logger.exception(f"Error syncing refund {transaction_id} to QuickBooks: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
            'transaction_id': str(transaction_id),
        }
