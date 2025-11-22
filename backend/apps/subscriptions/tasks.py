"""
Subscription billing and dunning management Celery tasks

This module handles all subscription-related background tasks including:
- Processing subscription renewals
- Handling failed payments (dunning workflow)
- Canceling expired subscriptions
- Sending subscription reminders
"""

import logging
from decimal import Decimal
from datetime import timedelta
from typing import Dict, List, Optional

from celery import shared_task
from django.db import transaction as db_transaction
from django.db.models import Q
from django.utils import timezone

from apps.subscriptions.models import Subscription, SubscriptionEvent
from apps.transactions.models import Transaction
from apps.customers.models import Customer

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    max_retries=2,
    time_limit=1800,
    soft_time_limit=1770
)
def process_subscription_renewals(self) -> dict:
    """
    Daily task to process subscription renewals.

    This task:
    1. Finds subscriptions due for renewal today
    2. Creates renewal transaction
    3. Processes payment
    4. Extends subscription period on success
    5. Handles payment failures with dunning workflow

    Returns:
        dict: Summary of renewal processing
    """
    try:
        today = timezone.now().date()
        now = timezone.now()

        # Get subscriptions due for renewal
        subscriptions_to_renew = Subscription.objects.filter(
            status='active',
            auto_renewal_enabled=True,
            next_billing_date__date=today
        ).select_related('customer', 'user', 'product', 'referred_by_agent')

        renewed_count = 0
        failed_count = 0
        total_revenue = Decimal('0.00')
        results = []

        for subscription in subscriptions_to_renew:
            try:
                result = renew_subscription.delay(str(subscription.id))
                results.append({
                    'subscription_id': str(subscription.id),
                    'subscription_number': subscription.subscription_number,
                    'task_id': result.id,
                })
                renewed_count += 1

            except Exception as e:
                logger.error(
                    f"Error queueing renewal for subscription {subscription.subscription_number}: {e}"
                )
                failed_count += 1

        return {
            'success': True,
            'date': today.isoformat(),
            'subscriptions_queued': renewed_count,
            'failed_to_queue': failed_count,
            'results': results,
        }

    except Exception as e:
        logger.exception(f"Error processing subscription renewals: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
        }


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=300,
    time_limit=600,
    soft_time_limit=570,
    queue='critical'
)
def renew_subscription(self, subscription_id: str) -> dict:
    """
    Renew a single subscription.

    This task:
    1. Creates renewal transaction
    2. Processes payment
    3. Updates subscription period on success
    4. Handles payment failure with dunning

    Args:
        subscription_id: UUID of the subscription

    Returns:
        dict: Renewal result
    """
    try:
        with db_transaction.atomic():
            # Lock subscription to prevent concurrent renewals
            try:
                subscription = Subscription.objects.select_for_update(nowait=True).get(
                    pk=subscription_id
                )
            except Subscription.DoesNotExist:
                logger.error(f"Subscription {subscription_id} not found")
                return {'success': False, 'error': 'Subscription not found'}
            except Exception as e:
                logger.warning(f"Failed to acquire lock for subscription {subscription_id}: {e}")
                raise self.retry(exc=e, countdown=60)

            # Validate subscription can be renewed
            if subscription.status != 'active':
                logger.warning(
                    f"Subscription {subscription.subscription_number} not active (status: {subscription.status})"
                )
                return {'success': False, 'error': f'Subscription not active (status: {subscription.status})'}

            if not subscription.auto_renewal_enabled:
                logger.info(f"Subscription {subscription.subscription_number} has auto-renewal disabled")
                return {'success': False, 'error': 'Auto-renewal disabled'}

            # Generate transaction number
            transaction_number = f"TXN-{timezone.now().strftime('%Y%m%d%H%M%S')}-{subscription.subscription_number}"

            # Create renewal transaction
            transaction = Transaction.objects.create(
                transaction_number=transaction_number,
                customer=subscription.customer,
                user=subscription.user,
                subscription=subscription,
                product=subscription.product,
                transaction_type='subscription_charge',
                status='pending',
                currency=subscription.currency,
                subtotal=subscription.amount,
                tax_amount=Decimal('0.00'),  # TODO: Calculate tax
                discount_amount=Decimal('0.00'),
                total_amount=subscription.amount,
                net_amount=subscription.amount,
                payment_method=subscription.payment_method,
                payment_gateway=subscription.payment_gateway,
                referred_by_agent=subscription.referred_by_agent,
                referral_chain=[],  # Will be populated if agent exists
                metadata={
                    'subscription_id': str(subscription.id),
                    'subscription_number': subscription.subscription_number,
                    'renewal_count': subscription.renewal_count + 1,
                    'billing_period': subscription.billing_period,
                }
            )

            # Populate commission rates from config
            if subscription.referred_by_agent:
                transaction.populate_commission_rates()
                transaction.save()

            logger.info(
                f"Created renewal transaction {transaction.transaction_number} "
                f"for subscription {subscription.subscription_number}"
            )

        # Process payment (outside atomic block to allow independent failure handling)
        try:
            # TODO: Implement actual payment processing
            # For now, simulate successful payment
            payment_successful = True

            if payment_successful:
                with db_transaction.atomic():
                    # Update transaction status
                    transaction.status = 'completed'
                    transaction.completed_at = timezone.now()
                    transaction.save()

                    # Update subscription
                    subscription.renewal_count += 1
                    subscription.last_billing_date = timezone.now()

                    # Calculate next billing date
                    if subscription.billing_period == 'monthly':
                        subscription.next_billing_date = timezone.now() + timedelta(days=30)
                    elif subscription.billing_period == 'quarterly':
                        subscription.next_billing_date = timezone.now() + timedelta(days=90)
                    elif subscription.billing_period == 'annual':
                        subscription.next_billing_date = timezone.now() + timedelta(days=365)
                    elif subscription.billing_interval_days:
                        subscription.next_billing_date = timezone.now() + timedelta(
                            days=subscription.billing_interval_days
                        )

                    subscription.current_period_start = timezone.now()
                    subscription.current_period_end = subscription.next_billing_date
                    subscription.total_paid += subscription.amount

                    # Reset dunning fields on successful payment
                    subscription.failed_payment_count = 0
                    subscription.dunning_level = 0
                    subscription.next_retry_date = None
                    subscription.outstanding_balance = Decimal('0.00')

                    subscription.save()

                    # Create subscription event
                    SubscriptionEvent.objects.create(
                        subscription=subscription,
                        event_type='renewed',
                        description=f'Subscription renewed successfully',
                        transaction=transaction,
                        metadata={
                            'amount': str(subscription.amount),
                            'renewal_count': subscription.renewal_count,
                        }
                    )

                logger.info(
                    f"Successfully renewed subscription {subscription.subscription_number}: "
                    f"{subscription.amount} {subscription.currency}"
                )

                # Trigger commission calculation
                from apps.commissions.tasks import calculate_transaction_commissions
                calculate_transaction_commissions.delay(str(transaction.id))

                # Send confirmation email
                from apps.users.tasks import send_email_task
                send_email_task.delay(
                    to_email=subscription.customer.email,
                    subject='Subscription Renewed Successfully',
                    template='emails/subscription_renewed.html',
                    context={
                        'customer_name': subscription.customer.get_full_name(),
                        'subscription_number': subscription.subscription_number,
                        'amount': subscription.amount,
                        'currency': subscription.currency,
                        'next_billing_date': subscription.next_billing_date.strftime('%Y-%m-%d'),
                    }
                )

                return {
                    'success': True,
                    'subscription_id': str(subscription.id),
                    'subscription_number': subscription.subscription_number,
                    'transaction_id': str(transaction.id),
                    'amount': float(subscription.amount),
                    'next_billing_date': subscription.next_billing_date.isoformat(),
                }

            else:
                # Payment failed - start dunning process
                handle_failed_subscription_payment.delay(str(subscription.id), str(transaction.id))

                return {
                    'success': False,
                    'subscription_id': str(subscription.id),
                    'subscription_number': subscription.subscription_number,
                    'error': 'Payment failed',
                }

        except Exception as e:
            logger.exception(
                f"Error processing payment for subscription {subscription.subscription_number}: {e}"
            )
            # Mark transaction as failed
            transaction.status = 'failed'
            transaction.save()

            # Start dunning process
            handle_failed_subscription_payment.delay(str(subscription.id), str(transaction.id))

            raise

    except Exception as e:
        logger.exception(f"Error renewing subscription {subscription_id}: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300 * (2 ** self.request.retries))

        return {
            'success': False,
            'error': str(e),
            'subscription_id': str(subscription_id),
        }


@shared_task(
    bind=True,
    max_retries=2,
    time_limit=600,
    soft_time_limit=570
)
def handle_failed_subscription_payment(
    self,
    subscription_id: str,
    transaction_id: str
) -> dict:
    """
    Handle failed subscription payment with dunning workflow.

    This task:
    1. Increments dunning level
    2. Updates subscription status
    3. Schedules payment retry
    4. Sends dunning email

    Args:
        subscription_id: UUID of the subscription
        transaction_id: UUID of the failed transaction

    Returns:
        dict: Dunning result
    """
    try:
        with db_transaction.atomic():
            subscription = Subscription.objects.select_for_update().get(pk=subscription_id)

            # Increment dunning level
            subscription.increment_dunning_level()
            subscription.outstanding_balance += subscription.amount
            subscription.save()

            # Create subscription event
            SubscriptionEvent.objects.create(
                subscription=subscription,
                event_type='payment_failed',
                description=f'Payment failed (attempt {subscription.failed_payment_count})',
                transaction_id=transaction_id if transaction_id else None,
                metadata={
                    'dunning_level': subscription.dunning_level,
                    'failed_payment_count': subscription.failed_payment_count,
                    'next_retry_date': subscription.next_retry_date.isoformat() if subscription.next_retry_date else None,
                }
            )

            logger.warning(
                f"Payment failed for subscription {subscription.subscription_number} "
                f"(attempt {subscription.failed_payment_count}, dunning level {subscription.dunning_level})"
            )

        # Send dunning email
        send_dunning_email.delay(str(subscription.id), subscription.failed_payment_count)

        # Schedule payment retry if under max attempts
        if subscription.failed_payment_count < 5:
            # Schedule retry task
            retry_subscription_payment.apply_async(
                args=[str(subscription.id)],
                eta=subscription.next_retry_date
            )

        else:
            # Max attempts reached - cancel subscription
            logger.error(
                f"Max payment attempts reached for subscription {subscription.subscription_number}"
            )
            cancel_subscription.delay(
                str(subscription.id),
                reason='payment_failure',
                notes=f'Cancelled after {subscription.failed_payment_count} failed payment attempts'
            )

        return {
            'success': True,
            'subscription_id': str(subscription.id),
            'dunning_level': subscription.dunning_level,
            'failed_payment_count': subscription.failed_payment_count,
            'next_retry_date': subscription.next_retry_date.isoformat() if subscription.next_retry_date else None,
        }

    except Exception as e:
        logger.exception(f"Error handling failed payment for subscription {subscription_id}: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
            'subscription_id': str(subscription_id),
        }


@shared_task(
    bind=True,
    max_retries=3,
    time_limit=600,
    soft_time_limit=570
)
def retry_subscription_payment(self, subscription_id: str) -> dict:
    """
    Retry payment for a failed subscription.

    Args:
        subscription_id: UUID of the subscription

    Returns:
        dict: Retry result
    """
    try:
        subscription = Subscription.objects.select_related('customer').get(pk=subscription_id)

        # Check if retry is appropriate
        if not subscription.should_retry_payment():
            logger.info(f"Skipping payment retry for subscription {subscription.subscription_number}")
            return {'success': False, 'error': 'Retry not due or max attempts exceeded'}

        logger.info(f"Retrying payment for subscription {subscription.subscription_number}")

        # Attempt to renew subscription again
        result = renew_subscription.delay(str(subscription.id))

        return {
            'success': True,
            'subscription_id': str(subscription.id),
            'retry_task_id': result.id,
        }

    except Exception as e:
        logger.exception(f"Error retrying payment for subscription {subscription_id}: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=600)

        return {
            'success': False,
            'error': str(e),
            'subscription_id': str(subscription_id),
        }


@shared_task(
    bind=True,
    max_retries=2,
    time_limit=1800,
    soft_time_limit=1770
)
def send_dunning_emails(self) -> dict:
    """
    Daily task to send dunning reminder emails for subscriptions with failed payments.

    This task sends escalating reminders based on dunning level:
    - Level 1: Friendly reminder (day 2)
    - Level 2: Payment reminder (day 4)
    - Level 3: Urgent notice (day 8)
    - Level 4: Final warning (day 16)
    - Level 5: Cancellation notice (day 32)

    Returns:
        dict: Summary of emails sent
    """
    try:
        # Get subscriptions with outstanding balance and past_due status
        subscriptions_past_due = Subscription.objects.filter(
            status='past_due',
            outstanding_balance__gt=0
        ).select_related('customer')

        emails_sent = 0
        errors = []

        for subscription in subscriptions_past_due:
            try:
                send_dunning_email.delay(str(subscription.id), subscription.failed_payment_count)
                emails_sent += 1

            except Exception as e:
                logger.error(f"Error sending dunning email for subscription {subscription.id}: {e}")
                errors.append({
                    'subscription_id': str(subscription.id),
                    'error': str(e),
                })

        return {
            'success': True,
            'emails_sent': emails_sent,
            'errors': errors,
        }

    except Exception as e:
        logger.exception(f"Error sending dunning emails: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
        }


@shared_task(queue='low')
def send_dunning_email(subscription_id: str, attempt_number: int) -> dict:
    """
    Send dunning email for a specific subscription.

    Args:
        subscription_id: UUID of the subscription
        attempt_number: Payment failure attempt number

    Returns:
        dict: Email send result
    """
    try:
        from apps.users.tasks import send_email_task

        subscription = Subscription.objects.select_related('customer', 'product').get(
            pk=subscription_id
        )

        # Determine email template and subject based on attempt number
        email_templates = {
            1: ('Friendly Payment Reminder', 'emails/dunning_reminder_1.html'),
            2: ('Payment Required', 'emails/dunning_reminder_2.html'),
            3: ('Urgent: Payment Required', 'emails/dunning_urgent.html'),
            4: ('Final Warning: Subscription Cancellation', 'emails/dunning_final.html'),
            5: ('Subscription Cancelled', 'emails/dunning_cancelled.html'),
        }

        subject, template = email_templates.get(
            attempt_number,
            ('Payment Reminder', 'emails/dunning_reminder_1.html')
        )

        context = {
            'customer_name': subscription.customer.get_full_name(),
            'subscription_number': subscription.subscription_number,
            'product_name': subscription.product.name,
            'amount': subscription.amount,
            'currency': subscription.currency,
            'outstanding_balance': subscription.outstanding_balance,
            'attempt_number': attempt_number,
            'next_retry_date': subscription.next_retry_date.strftime('%Y-%m-%d') if subscription.next_retry_date else '',
        }

        send_email_task.delay(
            to_email=subscription.customer.email,
            subject=subject,
            template=template,
            context=context
        )

        logger.info(
            f"Sent dunning email (attempt {attempt_number}) for subscription {subscription.subscription_number}"
        )

        return {'success': True, 'subscription_id': str(subscription.id)}

    except Exception as e:
        logger.error(f"Error sending dunning email for subscription {subscription_id}: {e}")
        return {'success': False, 'error': str(e)}


@shared_task(
    bind=True,
    max_retries=2,
    time_limit=1800,
    soft_time_limit=1770
)
def cancel_expired_subscriptions(self) -> dict:
    """
    Daily task to cancel subscriptions that have expired.

    This task:
    1. Finds subscriptions past end_date still marked as active
    2. Updates status to expired
    3. Sends notification
    4. Revokes access

    Returns:
        dict: Summary of cancelled subscriptions
    """
    try:
        now = timezone.now()

        # Get expired subscriptions still marked as active
        expired_subscriptions = Subscription.objects.filter(
            Q(status='active') | Q(status='past_due'),
            end_date__isnull=False,
            end_date__lt=now
        ).select_related('customer', 'product')

        cancelled_count = 0
        errors = []

        for subscription in expired_subscriptions:
            try:
                cancel_subscription.delay(
                    str(subscription.id),
                    reason='no_longer_needed',
                    notes='Automatically expired - end date reached'
                )
                cancelled_count += 1

            except Exception as e:
                logger.error(f"Error cancelling expired subscription {subscription.id}: {e}")
                errors.append({
                    'subscription_id': str(subscription.id),
                    'error': str(e),
                })

        return {
            'success': True,
            'subscriptions_cancelled': cancelled_count,
            'errors': errors,
        }

    except Exception as e:
        logger.exception(f"Error cancelling expired subscriptions: {e}")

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
def cancel_subscription(
    self,
    subscription_id: str,
    reason: str = 'other',
    notes: str = '',
    cancelled_by_user_id: Optional[str] = None
) -> dict:
    """
    Cancel a subscription.

    Args:
        subscription_id: UUID of the subscription
        reason: Cancellation reason
        notes: Additional notes
        cancelled_by_user_id: Optional UUID of user who cancelled

    Returns:
        dict: Cancellation result
    """
    try:
        with db_transaction.atomic():
            subscription = Subscription.objects.select_for_update().get(pk=subscription_id)

            # Check if already cancelled
            if subscription.status in ['cancelled', 'expired']:
                logger.warning(f"Subscription {subscription.subscription_number} already {subscription.status}")
                return {'success': False, 'error': f'Subscription already {subscription.status}'}

            # Update subscription
            subscription.status = 'cancelled' if reason != 'payment_failure' else 'expired'
            subscription.cancelled_at = timezone.now()
            subscription.cancellation_reason = reason
            subscription.cancellation_notes = notes
            subscription.auto_renewal_enabled = False

            if cancelled_by_user_id:
                from apps.users.models import User
                try:
                    subscription.cancelled_by = User.objects.get(pk=cancelled_by_user_id)
                except User.DoesNotExist:
                    pass

            subscription.save()

            # Create subscription event
            SubscriptionEvent.objects.create(
                subscription=subscription,
                event_type='cancelled',
                description=f'Subscription cancelled: {reason}',
                metadata={
                    'reason': reason,
                    'notes': notes,
                }
            )

            logger.info(
                f"Cancelled subscription {subscription.subscription_number} (reason: {reason})"
            )

        # Send cancellation email
        from apps.users.tasks import send_email_task
        send_email_task.delay(
            to_email=subscription.customer.email,
            subject='Subscription Cancelled',
            template='emails/subscription_cancelled.html',
            context={
                'customer_name': subscription.customer.get_full_name(),
                'subscription_number': subscription.subscription_number,
                'product_name': subscription.product.name,
                'cancelled_date': subscription.cancelled_at.strftime('%Y-%m-%d'),
            }
        )

        return {
            'success': True,
            'subscription_id': str(subscription.id),
            'subscription_number': subscription.subscription_number,
            'status': subscription.status,
        }

    except Exception as e:
        logger.exception(f"Error cancelling subscription {subscription_id}: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
            'subscription_id': str(subscription_id),
        }


@shared_task(
    bind=True,
    max_retries=3,
    time_limit=60,
    soft_time_limit=50
)
def send_subscription_webhook(self, event_id: int) -> dict:
    """
    Send subscription event to configured webhook URLs

    Args:
        event_id: ID of the subscription event

    Returns:
        dict: Webhook delivery results
    """
    try:
        import requests

        event = SubscriptionEvent.objects.select_related('subscription').get(id=event_id)
    except SubscriptionEvent.DoesNotExist:
        logger.error(f"SubscriptionEvent {event_id} not found")
        return {'success': False, 'error': 'Event not found'}

    # Get webhook URLs from settings
    webhook_urls = getattr(settings, 'SUBSCRIPTION_WEBHOOK_URLS', [])

    if not webhook_urls:
        logger.debug('No webhook URLs configured')
        return {'success': True, 'message': 'No webhooks configured'}

    # Prepare webhook payload
    payload = {
        'event_id': event.id,
        'event_type': event.event_type,
        'timestamp': event.created_at.isoformat(),
        'subscription': {
            'id': str(event.subscription.id),
            'subscription_number': event.subscription.subscription_number,
            'customer_id': str(event.subscription.customer.id),
            'customer_email': event.subscription.customer.email,
            'product_id': str(event.subscription.product.id),
            'product_name': event.subscription.product.name,
            'status': event.subscription.status,
            'billing_period': event.subscription.billing_period,
            'amount': str(event.subscription.amount),
            'currency': event.subscription.currency,
        },
        'event_data': event.metadata,
        'description': event.description
    }

    results = []
    for url in webhook_urls:
        try:
            response = requests.post(
                url,
                json=payload,
                headers={
                    'Content-Type': 'application/json',
                    'X-ReAnalytics-Event': event.event_type,
                    'X-ReAnalytics-Signature': 'TODO'  # Add HMAC signature
                },
                timeout=10
            )
            results.append({
                'url': url,
                'status_code': response.status_code,
                'success': 200 <= response.status_code < 300
            })
            logger.info(
                f"Webhook delivered to {url}: {response.status_code} for event {event_id}"
            )
        except requests.exceptions.RequestException as e:
            logger.error(f"Webhook delivery failed to {url}: {e}")
            results.append({
                'url': url,
                'error': str(e),
                'success': False
            })

    # Check if all webhooks failed
    all_failed = all(not r['success'] for r in results)
    if all_failed and self.request.retries < self.max_retries:
        logger.warning(f"All webhooks failed for event {event_id}, retrying...")
        raise self.retry(countdown=60 * (2 ** self.request.retries))

    return {
        'success': not all_failed,
        'event_id': event_id,
        'results': results
    }


@shared_task(queue='low')
def send_renewal_reminder(subscription_id: str) -> dict:
    """
    Send renewal reminder email for a specific subscription

    Args:
        subscription_id: UUID of the subscription

    Returns:
        dict: Email send result
    """
    try:
        from apps.users.tasks import send_email_task

        subscription = Subscription.objects.select_related('customer', 'product').get(
            pk=subscription_id
        )

        if subscription.status != 'active':
            logger.info(f"Skipping renewal reminder for inactive subscription {subscription_id}")
            return {'success': False, 'error': 'Subscription not active'}

        # Calculate days until renewal
        if not subscription.next_billing_date:
            return {'success': False, 'error': 'No next billing date'}

        days_until = (subscription.next_billing_date - timezone.now()).days

        context = {
            'customer_name': subscription.customer.get_full_name(),
            'subscription_number': subscription.subscription_number,
            'product_name': subscription.product.name,
            'amount': subscription.amount,
            'currency': subscription.currency,
            'next_billing_date': subscription.next_billing_date.strftime('%Y-%m-%d'),
            'days_until_renewal': days_until,
        }

        send_email_task.delay(
            to_email=subscription.customer.email,
            subject=f'Subscription Renewal Reminder - {days_until} days',
            template='emails/subscription_reminder.html',
            context=context
        )

        logger.info(
            f"Sent renewal reminder for subscription {subscription.subscription_number}"
        )

        return {'success': True, 'subscription_id': str(subscription.id)}

    except Exception as e:
        logger.error(f"Error sending renewal reminder for subscription {subscription_id}: {e}")
        return {'success': False, 'error': str(e)}


@shared_task(
    bind=True,
    max_retries=2,
    time_limit=1800,
    soft_time_limit=1770
)
def send_subscription_reminders(self) -> dict:
    """
    Daily task to send proactive subscription renewal reminders.

    Sends reminders at:
    - 7 days before renewal
    - 3 days before renewal
    - 1 day before renewal

    Returns:
        dict: Summary of reminders sent
    """
    try:
        now = timezone.now()

        # Days to send reminders
        reminder_days = [7, 3, 1]
        reminders_sent = 0
        errors = []

        for days in reminder_days:
            target_date = (now + timedelta(days=days)).date()

            subscriptions = Subscription.objects.filter(
                status='active',
                auto_renewal_enabled=True,
                next_billing_date__date=target_date,
                next_billing_notification_sent=False
            ).select_related('customer', 'product')

            for subscription in subscriptions:
                try:
                    from apps.users.tasks import send_email_task

                    context = {
                        'customer_name': subscription.customer.get_full_name(),
                        'subscription_number': subscription.subscription_number,
                        'product_name': subscription.product.name,
                        'amount': subscription.amount,
                        'currency': subscription.currency,
                        'next_billing_date': subscription.next_billing_date.strftime('%Y-%m-%d'),
                        'days_until_renewal': days,
                    }

                    send_email_task.delay(
                        to_email=subscription.customer.email,
                        subject=f'Subscription Renewal Reminder - {days} days',
                        template='emails/subscription_reminder.html',
                        context=context
                    )

                    # Mark notification as sent
                    subscription.next_billing_notification_sent = True
                    subscription.save()

                    reminders_sent += 1

                except Exception as e:
                    logger.error(f"Error sending reminder for subscription {subscription.id}: {e}")
                    errors.append({
                        'subscription_id': str(subscription.id),
                        'error': str(e),
                    })

        return {
            'success': True,
            'reminders_sent': reminders_sent,
            'errors': errors,
        }

    except Exception as e:
        logger.exception(f"Error sending subscription reminders: {e}")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=300)

        return {
            'success': False,
            'error': str(e),
        }
