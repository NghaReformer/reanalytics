"""
Subscription service functions
Business logic for subscription operations, event tracking, and webhooks
"""

import logging
from typing import Dict, Optional
from decimal import Decimal
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from django.conf import settings

from .models import Subscription, SubscriptionEvent

logger = logging.getLogger(__name__)


def create_subscription_event(
    subscription: Subscription,
    event_type: str,
    user=None,
    description: str = '',
    old_value: Optional[Dict] = None,
    new_value: Optional[Dict] = None,
    transaction_obj=None,
    metadata: Optional[Dict] = None,
    request=None
) -> SubscriptionEvent:
    """
    Create a subscription event for tracking and webhooks

    Args:
        subscription: Subscription instance
        event_type: Type of event (created, activated, renewed, etc.)
        user: User who triggered the event
        description: Human-readable description
        old_value: Previous state before event
        new_value: New state after event
        transaction_obj: Related transaction if applicable
        metadata: Additional event data
        request: HTTP request for IP/user agent capture

    Returns:
        SubscriptionEvent instance
    """
    event_data = metadata or {}

    # Add standard metadata
    event_data.update({
        'subscription_number': subscription.subscription_number,
        'customer_id': str(subscription.customer.id),
        'product_id': str(subscription.product.id),
        'status': subscription.status,
    })

    event = SubscriptionEvent.objects.create(
        subscription=subscription,
        event_type=event_type,
        description=description or f'Subscription {event_type}',
        old_value=old_value,
        new_value=new_value,
        transaction=transaction_obj,
        metadata=event_data,
        created_by=user
    )

    logger.info(
        f"Created subscription event: {subscription.subscription_number} - {event_type}"
    )

    # Trigger webhook notification asynchronously
    try:
        from apps.subscriptions.tasks import send_subscription_webhook
        send_subscription_webhook.delay(event.id)
    except Exception as e:
        logger.error(f"Failed to queue webhook for event {event.id}: {e}")

    return event


def get_client_ip(request) -> Optional[str]:
    """Extract client IP from request"""
    if not request:
        return None

    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def process_subscription_renewal(subscription: Subscription) -> Dict:
    """
    Process subscription renewal

    Args:
        subscription: Subscription to renew

    Returns:
        dict: Result with success status and details
    """
    try:
        # Validate subscription can be renewed
        if subscription.status not in ['active', 'expired']:
            return {
                'success': False,
                'error': f'Cannot renew subscription with status: {subscription.status}'
            }

        if not subscription.auto_renewal_enabled and subscription.status != 'expired':
            return {
                'success': False,
                'error': 'Auto-renewal is disabled'
            }

        # Queue renewal task
        from apps.subscriptions.tasks import renew_subscription
        result = renew_subscription.delay(str(subscription.id))

        return {
            'success': True,
            'message': 'Renewal queued successfully',
            'task_id': result.id
        }

    except Exception as e:
        logger.exception(f"Error processing renewal for subscription {subscription.id}: {e}")
        return {
            'success': False,
            'error': str(e)
        }


def cancel_subscription(
    subscription: Subscription,
    reason: str = '',
    immediate: bool = False,
    user=None
) -> Dict:
    """
    Cancel a subscription

    Args:
        subscription: Subscription to cancel
        reason: Cancellation reason
        immediate: Cancel immediately vs at end of period
        user: User performing cancellation

    Returns:
        dict: Result with success status and details
    """
    try:
        with transaction.atomic():
            # Validate subscription can be cancelled
            if subscription.status in ['cancelled', 'expired']:
                return {
                    'success': False,
                    'error': f'Subscription already {subscription.status}'
                }

            # Store old status for event
            old_status = subscription.status

            # Update subscription
            subscription.status = 'cancelled'
            subscription.auto_renewal_enabled = False
            subscription.cancelled_at = timezone.now()
            subscription.cancellation_notes = reason
            subscription.cancelled_by = user

            if immediate:
                subscription.end_date = timezone.now()
            else:
                # Cancel at end of billing period
                subscription.cancel_at_period_end = True
                if subscription.next_billing_date:
                    subscription.end_date = subscription.next_billing_date

            subscription.save()

            # Create cancellation event
            create_subscription_event(
                subscription=subscription,
                event_type='cancelled',
                user=user,
                description=f'Subscription cancelled: {reason}',
                old_value={'status': old_status},
                new_value={'status': 'cancelled'},
                metadata={
                    'reason': reason,
                    'immediate': immediate,
                    'end_date': subscription.end_date.isoformat() if subscription.end_date else None
                }
            )

        logger.info(f"Cancelled subscription {subscription.subscription_number}")

        # Send cancellation email
        try:
            from apps.users.tasks import send_email_task
            send_email_task.delay(
                to_email=subscription.customer.email,
                subject='Subscription Cancelled',
                template='emails/subscription_cancelled.html',
                context={
                    'customer_name': subscription.customer.get_full_name(),
                    'subscription_number': subscription.subscription_number,
                    'product_name': subscription.product.name,
                    'end_date': subscription.end_date.strftime('%Y-%m-%d') if subscription.end_date else 'immediately',
                }
            )
        except Exception as e:
            logger.error(f"Failed to send cancellation email: {e}")

        return {
            'success': True,
            'message': 'Subscription cancelled successfully',
            'end_date': subscription.end_date.isoformat() if subscription.end_date else None
        }

    except Exception as e:
        logger.exception(f"Error cancelling subscription {subscription.id}: {e}")
        return {
            'success': False,
            'error': str(e)
        }


def pause_subscription(subscription: Subscription, user=None) -> Dict:
    """
    Pause a subscription

    Args:
        subscription: Subscription to pause
        user: User performing pause

    Returns:
        dict: Result with success status
    """
    try:
        with transaction.atomic():
            if subscription.status != 'active':
                return {
                    'success': False,
                    'error': 'Only active subscriptions can be paused'
                }

            old_status = subscription.status
            subscription.status = 'suspended'
            subscription.save()

            create_subscription_event(
                subscription=subscription,
                event_type='suspended',
                user=user,
                description='Subscription paused',
                old_value={'status': old_status},
                new_value={'status': 'suspended'}
            )

        return {
            'success': True,
            'message': 'Subscription paused successfully'
        }

    except Exception as e:
        logger.exception(f"Error pausing subscription {subscription.id}: {e}")
        return {
            'success': False,
            'error': str(e)
        }


def resume_subscription(subscription: Subscription, user=None) -> Dict:
    """
    Resume a paused subscription

    Args:
        subscription: Subscription to resume
        user: User performing resume

    Returns:
        dict: Result with success status
    """
    try:
        with transaction.atomic():
            if subscription.status != 'suspended':
                return {
                    'success': False,
                    'error': 'Only paused subscriptions can be resumed'
                }

            old_status = subscription.status
            subscription.status = 'active'
            subscription.save()

            create_subscription_event(
                subscription=subscription,
                event_type='reactivated',
                user=user,
                description='Subscription resumed',
                old_value={'status': old_status},
                new_value={'status': 'active'}
            )

        return {
            'success': True,
            'message': 'Subscription resumed successfully'
        }

    except Exception as e:
        logger.exception(f"Error resuming subscription {subscription.id}: {e}")
        return {
            'success': False,
            'error': str(e)
        }


def upgrade_subscription(
    subscription: Subscription,
    new_product,
    user=None
) -> Dict:
    """
    Upgrade subscription to higher tier

    Args:
        subscription: Subscription to upgrade
        new_product: New product to upgrade to
        user: User performing upgrade

    Returns:
        dict: Result with success status
    """
    try:
        with transaction.atomic():
            # Validate upgrade
            if subscription.status not in ['active', 'trial']:
                return {
                    'success': False,
                    'error': 'Only active subscriptions can be upgraded'
                }

            # Get current price for comparison
            current_price = subscription.amount
            new_price = new_product.prices.filter(
                is_current=True,
                price_type=subscription.billing_period
            ).first()

            if not new_price:
                return {
                    'success': False,
                    'error': 'No pricing available for selected product and billing period'
                }

            if new_price.amount <= current_price:
                return {
                    'success': False,
                    'error': 'New product must be higher tier than current'
                }

            # Store old product info
            old_product = subscription.product
            old_amount = subscription.amount

            # Update subscription
            subscription.product = new_product
            subscription.product_price = new_price
            subscription.amount = new_price.amount
            subscription.currency = new_price.currency
            subscription.save()

            # Create upgrade event
            create_subscription_event(
                subscription=subscription,
                event_type='upgraded',
                user=user,
                description=f'Upgraded from {old_product.name} to {new_product.name}',
                old_value={
                    'product_id': str(old_product.id),
                    'product_name': old_product.name,
                    'amount': str(old_amount)
                },
                new_value={
                    'product_id': str(new_product.id),
                    'product_name': new_product.name,
                    'amount': str(new_price.amount)
                }
            )

        return {
            'success': True,
            'message': f'Upgraded from {old_product.name} to {new_product.name}',
            'new_price': str(new_price.amount)
        }

    except Exception as e:
        logger.exception(f"Error upgrading subscription {subscription.id}: {e}")
        return {
            'success': False,
            'error': str(e)
        }


def downgrade_subscription(
    subscription: Subscription,
    new_product,
    user=None
) -> Dict:
    """
    Downgrade subscription to lower tier

    Args:
        subscription: Subscription to downgrade
        new_product: New product to downgrade to
        user: User performing downgrade

    Returns:
        dict: Result with success status
    """
    try:
        with transaction.atomic():
            # Validate downgrade
            if subscription.status not in ['active', 'trial']:
                return {
                    'success': False,
                    'error': 'Only active subscriptions can be downgraded'
                }

            # Get current price for comparison
            current_price = subscription.amount
            new_price = new_product.prices.filter(
                is_current=True,
                price_type=subscription.billing_period
            ).first()

            if not new_price:
                return {
                    'success': False,
                    'error': 'No pricing available for selected product and billing period'
                }

            if new_price.amount >= current_price:
                return {
                    'success': False,
                    'error': 'New product must be lower tier than current'
                }

            # Store old product info
            old_product = subscription.product
            old_amount = subscription.amount

            # Update subscription
            subscription.product = new_product
            subscription.product_price = new_price
            subscription.amount = new_price.amount
            subscription.currency = new_price.currency
            subscription.save()

            # Create downgrade event
            create_subscription_event(
                subscription=subscription,
                event_type='downgraded',
                user=user,
                description=f'Downgraded from {old_product.name} to {new_product.name}',
                old_value={
                    'product_id': str(old_product.id),
                    'product_name': old_product.name,
                    'amount': str(old_amount)
                },
                new_value={
                    'product_id': str(new_product.id),
                    'product_name': new_product.name,
                    'amount': str(new_price.amount)
                }
            )

        return {
            'success': True,
            'message': f'Downgraded from {old_product.name} to {new_product.name}',
            'new_price': str(new_price.amount)
        }

    except Exception as e:
        logger.exception(f"Error downgrading subscription {subscription.id}: {e}")
        return {
            'success': False,
            'error': str(e)
        }


def retry_subscription_payment(subscription: Subscription) -> Dict:
    """
    Retry failed payment for subscription

    Args:
        subscription: Subscription with failed payment

    Returns:
        dict: Result with success status
    """
    try:
        if subscription.failed_payment_count == 0:
            return {
                'success': False,
                'error': 'No failed payments to retry'
            }

        # Queue payment retry
        from apps.subscriptions.tasks import retry_subscription_payment as retry_task
        result = retry_task.delay(str(subscription.id))

        return {
            'success': True,
            'message': 'Payment retry queued',
            'task_id': result.id
        }

    except Exception as e:
        logger.exception(f"Error retrying payment for subscription {subscription.id}: {e}")
        return {
            'success': False,
            'error': str(e)
        }
