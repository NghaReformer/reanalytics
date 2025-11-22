"""
Commission calculation and processing Celery tasks

This module handles all commission-related background tasks including:
- Calculating commissions for transactions
- Auto-approving eligible commissions
- Generating commission payments
- Syncing commissions to QuickBooks

All tasks now use the services layer for proper transaction handling
and race condition protection.
"""

import logging
from decimal import Decimal
from typing import List, Optional
from datetime import timedelta

from celery import shared_task, group
from django.db import transaction as db_transaction
from django.db.models import Sum, F, Q
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist

from apps.commissions.models import (
    Commission,
    CommissionPayment,
    CommissionConfigAgent,
    CommissionConfigGlobal
)
from apps.commissions import services
from apps.transactions.models import Transaction
from apps.agents.models import Agent

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    time_limit=300,
    soft_time_limit=270,
    queue='critical'
)
def calculate_transaction_commissions(self, transaction_id: str) -> dict:
    """
    Calculate and create commission records for a transaction.

    NOW USES SERVICES LAYER for proper transaction handling and race condition protection.

    This is the CRITICAL commission calculation task that:
    1. Delegates to services.calculate_commission() for all business logic
    2. Handles retries for transient errors
    3. Sends notifications to agents
    4. Returns structured result

    IDEMPOTENCY: Handled by services layer using Redis cache with distributed locking.

    Args:
        transaction_id: UUID of the transaction

    Returns:
        dict: Summary of created commissions

    Raises:
        Retry: If database lock fails or temporary error occurs
    """
    try:
        # Use services layer for calculation
        result = services.calculate_commission(
            transaction_id=transaction_id,
            force_recalculation=False
        )

        # Send notifications if commissions were created
        if result.get('success') and result.get('commissions'):
            for commission_data in result['commissions']:
                send_commission_notification.delay(commission_data['commission_id'])

        logger.info(
            f"Successfully calculated commissions for transaction {transaction_id}: "
            f"{result.get('commissions_created', 0)} commissions"
        )

        return result

    except services.CommissionAlreadyExistsError as e:
        # Already processed - not an error
        logger.info(f"Commissions already exist for transaction {transaction_id}")
        return {
            'success': True,
            'already_processed': True,
            'transaction_id': str(transaction_id)
        }

    except services.CommissionValidationError as e:
        # Validation error - don't retry
        logger.warning(f"Validation error for transaction {transaction_id}: {e}")
        return {
            'success': False,
            'error': str(e),
            'transaction_id': str(transaction_id),
        }

    except services.CommissionError as e:
        # Check if this is a lock acquisition failure - retry
        if "lock" in str(e).lower():
            logger.warning(f"Lock acquisition failed for transaction {transaction_id}, retrying")
            if self.request.retries < self.max_retries:
                raise self.retry(exc=e, countdown=30)

        logger.error(f"Commission error for transaction {transaction_id}: {e}")
        return {
            'success': False,
            'error': str(e),
            'transaction_id': str(transaction_id),
        }

    except Exception as e:
        logger.exception(f"Unexpected error calculating commissions for transaction {transaction_id}: {e}")

        # Retry for transient errors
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
    time_limit=600,
    soft_time_limit=570
)
def process_pending_commissions(self, auto_approve_days: int = 7) -> dict:
    """
    Auto-approve commissions that have been pending for a specified number of days.

    This periodic task identifies eligible commissions and auto-approves them:
    - Commissions older than specified days
    - Associated transaction is completed
    - Not already approved or paid

    Args:
        auto_approve_days: Number of days to wait before auto-approval (default: 7)

    Returns:
        dict: Summary of approved commissions
    """
    try:
        cutoff_date = timezone.now() - timedelta(days=auto_approve_days)

        # Get pending commissions eligible for auto-approval
        eligible_commissions = Commission.objects.filter(
            status='pending',
            created_at__lte=cutoff_date,
            transaction__status='completed'
        ).select_related('transaction', 'agent')

        approved_count = 0
        approved_amount = Decimal('0.00')
        errors = []

        for commission in eligible_commissions:
            try:
                with db_transaction.atomic():
                    # Lock the commission to prevent concurrent updates
                    locked_commission = Commission.objects.select_for_update().get(pk=commission.id)

                    # Double-check status (may have changed since query)
                    if locked_commission.status != 'pending':
                        continue

                    # Auto-approve
                    locked_commission.status = 'approved'
                    locked_commission.approved_at = timezone.now()
                    locked_commission.approved_by = None  # System approval
                    locked_commission.notes = f"Auto-approved after {auto_approve_days} days"
                    locked_commission.save()

                    approved_count += 1
                    approved_amount += locked_commission.commission_amount

                    logger.info(
                        f"Auto-approved commission {locked_commission.id} for agent "
                        f"{locked_commission.agent.agent_code}: {locked_commission.commission_amount}"
                    )

            except Exception as e:
                logger.error(f"Error auto-approving commission {commission.id}: {e}")
                errors.append({'commission_id': str(commission.id), 'error': str(e)})

        return {
            'success': True,
            'approved_count': approved_count,
            'approved_amount': float(approved_amount),
            'errors': errors,
        }

    except Exception as e:
        logger.exception(f"Error processing pending commissions: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
        }


@shared_task(
    bind=True,
    max_retries=3,
    time_limit=600,
    soft_time_limit=570,
    queue='critical'
)
def generate_commission_payment(
    self,
    agent_id: str,
    commission_ids: Optional[List[str]] = None,
    payment_method: str = 'bank_transfer',
    min_payout_threshold: float = 0.00
) -> dict:
    """
    Generate a batch payment for an agent's approved commissions.

    NOW USES SERVICES LAYER for proper transaction handling and race condition protection.

    Args:
        agent_id: UUID of the agent
        commission_ids: Optional list of specific commission IDs (None = all approved)
        payment_method: Payment method (bank_transfer, paypal, stripe, etc.)
        min_payout_threshold: Minimum amount required for payout

    Returns:
        dict: Payment details and status
    """
    try:
        # Use services layer for payment creation
        result = services.create_commission_payment(
            agent_id=agent_id,
            commission_ids=commission_ids,
            payment_method=payment_method,
            min_payout_threshold=Decimal(str(min_payout_threshold)),
            processed_by_user=None  # System-generated payment
        )

        if result.get('success'):
            # Trigger payment processing task
            process_commission_payment.delay(result['payment_id'])

            logger.info(
                f"Created payment {result['payment_number']} for agent {result['agent_code']}: "
                f"{result['total_amount']} {result['currency']}"
            )

        return result

    except services.InsufficientCommissionError as e:
        logger.info(f"Insufficient commission balance for agent {agent_id}: {e}")
        return {
            'success': False,
            'error': str(e),
            'agent_id': str(agent_id),
        }

    except services.CommissionError as e:
        logger.error(f"Commission error generating payment for agent {agent_id}: {e}")

        # Retry on lock failures
        if "lock" in str(e).lower() and self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=60)

        return {
            'success': False,
            'error': str(e),
            'agent_id': str(agent_id),
        }

    except Exception as e:
        logger.exception(f"Unexpected error generating payment for agent {agent_id}: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))

        return {
            'success': False,
            'error': str(e),
            'agent_id': str(agent_id),
        }


@shared_task(
    bind=True,
    max_retries=5,
    time_limit=300,
    soft_time_limit=270
)
def process_commission_payment(self, payment_id: str) -> dict:
    """
    Process a commission payment through the payment gateway.

    This task handles the actual payment processing:
    1. Gets payment details
    2. Processes payment through gateway
    3. Updates payment status
    4. Marks commissions as paid
    5. Sends receipt to agent

    Args:
        payment_id: UUID of the CommissionPayment

    Returns:
        dict: Payment processing result
    """
    try:
        # Get payment
        try:
            payment = CommissionPayment.objects.select_related('agent').get(pk=payment_id)
        except CommissionPayment.DoesNotExist:
            logger.error(f"Payment {payment_id} not found")
            return {'success': False, 'error': 'Payment not found'}

        # Check if already processed
        if payment.status in ['completed', 'cancelled']:
            logger.warning(f"Payment {payment.payment_number} already {payment.status}")
            return {'success': False, 'error': f'Payment already {payment.status}'}

        # Update status to processing
        payment.status = 'processing'
        payment.save()

        # Process payment based on method
        # TODO: Implement actual payment gateway integration
        # For now, mark as completed (manual processing required)

        logger.info(f"Processing payment {payment.payment_number} via {payment.payment_method}")

        # Simulate payment processing
        # In production, this would call Stripe/PayPal/Bank Transfer API

        # Mark payment as completed
        with db_transaction.atomic():
            payment.status = 'completed'
            payment.completed_at = timezone.now()
            payment.save()

            # Mark all associated commissions as paid
            commissions = Commission.objects.filter(payment=payment)
            for commission in commissions:
                commission.status = 'paid'
                commission.paid_at = timezone.now()
                commission.save()

            logger.info(
                f"Completed payment {payment.payment_number}: "
                f"{payment.total_amount} {payment.currency} to {payment.agent.agent_code}"
            )

        # Send payment receipt email
        send_payment_receipt_email.delay(str(payment.id))

        # Sync to QuickBooks
        sync_commission_payment_to_quickbooks.delay(str(payment.id))

        return {
            'success': True,
            'payment_id': str(payment.id),
            'payment_number': payment.payment_number,
            'status': payment.status,
            'amount': float(payment.total_amount),
        }

    except Exception as e:
        logger.exception(f"Error processing commission payment {payment_id}: {e}")

        # Update payment status to failed
        try:
            payment = CommissionPayment.objects.get(pk=payment_id)
            payment.status = 'failed'
            payment.metadata['error'] = str(e)
            payment.metadata['failed_at'] = timezone.now().isoformat()
            payment.save()
        except Exception:
            pass

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300 * (2 ** self.request.retries))

        return {
            'success': False,
            'error': str(e),
            'payment_id': str(payment_id),
        }


@shared_task(
    bind=True,
    max_retries=3,
    time_limit=180,
    soft_time_limit=150
)
def sync_commission_to_quickbooks(self, commission_id: str) -> dict:
    """
    Sync a commission to QuickBooks as a journal entry.

    Args:
        commission_id: UUID of the commission

    Returns:
        dict: Sync result
    """
    try:
        # Get commission
        try:
            commission = Commission.objects.select_related(
                'agent', 'transaction'
            ).get(pk=commission_id)
        except Commission.DoesNotExist:
            logger.error(f"Commission {commission_id} not found")
            return {'success': False, 'error': 'Commission not found'}

        # TODO: Implement QuickBooks API integration
        # This would create a journal entry in QuickBooks

        logger.info(f"Syncing commission {commission.id} to QuickBooks")

        # Update sync metadata
        commission.metadata['quickbooks_synced_at'] = timezone.now().isoformat()
        commission.metadata['quickbooks_sync_status'] = 'synced'
        commission.save()

        return {
            'success': True,
            'commission_id': str(commission.id),
            'synced_at': timezone.now().isoformat(),
        }

    except Exception as e:
        logger.exception(f"Error syncing commission {commission_id} to QuickBooks: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
            'commission_id': str(commission_id),
        }


@shared_task(
    bind=True,
    max_retries=3,
    time_limit=180,
    soft_time_limit=150
)
def sync_commission_payment_to_quickbooks(self, payment_id: str) -> dict:
    """
    Sync a commission payment to QuickBooks as an expense.

    Args:
        payment_id: UUID of the CommissionPayment

    Returns:
        dict: Sync result
    """
    try:
        # Get payment
        try:
            payment = CommissionPayment.objects.select_related('agent').get(pk=payment_id)
        except CommissionPayment.DoesNotExist:
            logger.error(f"Payment {payment_id} not found")
            return {'success': False, 'error': 'Payment not found'}

        # TODO: Implement QuickBooks API integration
        # This would create an expense record in QuickBooks

        logger.info(f"Syncing payment {payment.payment_number} to QuickBooks")

        # Update sync metadata
        payment.metadata['quickbooks_synced_at'] = timezone.now().isoformat()
        payment.metadata['quickbooks_sync_status'] = 'synced'
        payment.save()

        return {
            'success': True,
            'payment_id': str(payment.id),
            'payment_number': payment.payment_number,
            'synced_at': timezone.now().isoformat(),
        }

    except Exception as e:
        logger.exception(f"Error syncing payment {payment_id} to QuickBooks: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
            'payment_id': str(payment_id),
        }


@shared_task(queue='low')
def send_commission_notification(commission_id: str) -> dict:
    """
    Send email notification to agent about new commission.

    Args:
        commission_id: UUID of the commission

    Returns:
        dict: Email send result
    """
    try:
        from apps.users.tasks import send_email_task

        # Get commission
        commission = Commission.objects.select_related(
            'agent', 'agent__user', 'transaction'
        ).get(pk=commission_id)

        # Prepare email data
        context = {
            'agent_name': commission.agent.user.get_full_name(),
            'commission_amount': commission.commission_amount,
            'currency': commission.currency,
            'level': commission.level,
            'transaction_number': commission.transaction.transaction_number,
            'commission_date': commission.created_at.strftime('%Y-%m-%d'),
        }

        # Send email via email task
        send_email_task.delay(
            to_email=commission.agent.email or commission.agent.user.email,
            subject='New Commission Earned',
            template='emails/commission_notification.html',
            context=context
        )

        logger.info(f"Sent commission notification for {commission.id} to {commission.agent.agent_code}")

        return {'success': True, 'commission_id': str(commission.id)}

    except Exception as e:
        logger.error(f"Error sending commission notification {commission_id}: {e}")
        return {'success': False, 'error': str(e)}


@shared_task(queue='low')
def send_payment_receipt_email(payment_id: str) -> dict:
    """
    Send payment receipt email to agent.

    Args:
        payment_id: UUID of the CommissionPayment

    Returns:
        dict: Email send result
    """
    try:
        from apps.users.tasks import send_email_task

        # Get payment
        payment = CommissionPayment.objects.select_related('agent', 'agent__user').get(pk=payment_id)

        # Get associated commissions
        commissions = payment.commissions.all()

        # Prepare email data
        context = {
            'agent_name': payment.agent.user.get_full_name(),
            'payment_number': payment.payment_number,
            'amount': payment.total_amount,
            'currency': payment.currency,
            'payment_method': payment.get_payment_method_display(),
            'payment_date': payment.completed_at.strftime('%Y-%m-%d') if payment.completed_at else '',
            'commission_count': commissions.count(),
            'commissions': [
                {
                    'transaction_number': c.transaction.transaction_number,
                    'amount': c.commission_amount,
                    'level': c.level,
                } for c in commissions
            ]
        }

        # Send email via email task
        send_email_task.delay(
            to_email=payment.agent.email or payment.agent.user.email,
            subject=f'Commission Payment Receipt - {payment.payment_number}',
            template='emails/payment_receipt.html',
            context=context
        )

        logger.info(f"Sent payment receipt for {payment.payment_number} to {payment.agent.agent_code}")

        return {'success': True, 'payment_id': str(payment.id)}

    except Exception as e:
        logger.error(f"Error sending payment receipt {payment_id}: {e}")
        return {'success': False, 'error': str(e)}


@shared_task(
    bind=True,
    time_limit=1800,
    soft_time_limit=1770
)
def process_weekly_commission_payments(self, min_payout_amount: Decimal = Decimal('50.00')) -> dict:
    """
    Weekly task to generate commission payments for all eligible agents.

    This task:
    1. Finds all agents with approved commissions
    2. Calculates total commission amount per agent
    3. Generates payment for agents meeting minimum payout threshold

    Args:
        min_payout_amount: Minimum amount required to generate payment

    Returns:
        dict: Summary of payments generated
    """
    try:
        # Get agents with approved unpaid commissions
        agents_with_commissions = Commission.objects.filter(
            status='approved',
            payment__isnull=True
        ).values('agent').annotate(
            total_amount=Sum('commission_amount')
        ).filter(
            total_amount__gte=min_payout_amount
        )

        payments_created = []
        errors = []

        for item in agents_with_commissions:
            agent_id = item['agent']
            total_amount = item['total_amount']

            try:
                # Generate payment for this agent
                result = generate_commission_payment.delay(
                    str(agent_id),
                    payment_method='bank_transfer'
                )

                payments_created.append({
                    'agent_id': str(agent_id),
                    'amount': float(total_amount),
                    'task_id': result.id,
                })

            except Exception as e:
                logger.error(f"Error creating payment for agent {agent_id}: {e}")
                errors.append({
                    'agent_id': str(agent_id),
                    'error': str(e),
                })

        return {
            'success': True,
            'payments_created': len(payments_created),
            'total_agents': len(payments_created),
            'payments': payments_created,
            'errors': errors,
        }

    except Exception as e:
        logger.exception(f"Error processing weekly commission payments: {e}")
        return {
            'success': False,
            'error': str(e),
        }
