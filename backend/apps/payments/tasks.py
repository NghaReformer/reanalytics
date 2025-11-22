"""
Celery tasks for asynchronous payment processing
Handles webhook processing, commission calculations, and notifications
"""

import logging
from decimal import Decimal
from typing import Dict, Any
from celery import shared_task
from django.utils import timezone
from django.db import transaction

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=300)
def process_stripe_webhook(self, event_data: Dict[str, Any]):
    """
    Process Stripe webhook event asynchronously

    Args:
        event_data: Full event data from Stripe

    Returns:
        bool: True if processed successfully
    """
    try:
        from apps.payments.webhooks import StripeWebhookHandler

        success = StripeWebhookHandler.handle_event(event_data)

        if not success:
            # Retry if processing failed
            raise self.retry(exc=Exception("Webhook processing failed"))

        return success

    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}", exc_info=True)
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=300)
def process_paypal_webhook(self, event_data: Dict[str, Any]):
    """
    Process PayPal webhook event asynchronously

    Args:
        event_data: Full event data from PayPal

    Returns:
        bool: True if processed successfully
    """
    try:
        from apps.payments.webhooks.paypal_webhooks import PayPalWebhookHandler

        success = PayPalWebhookHandler.handle_event(event_data)

        if not success:
            # Retry if processing failed
            raise self.retry(exc=Exception("PayPal webhook processing failed"))

        return success

    except Exception as e:
        logger.error(f"Error processing PayPal webhook: {str(e)}", exc_info=True)
        raise self.retry(exc=e)


@shared_task
def calculate_transaction_commissions(transaction_id: str):
    """
    Calculate and create commissions for a transaction

    Args:
        transaction_id: Transaction UUID as string
    """
    try:
        from apps.transactions.models import Transaction
        from apps.commissions.models import Commission

        txn = Transaction.objects.get(pk=transaction_id)

        # Calculate commissions using transaction-stored rates
        commission_data_list = txn.calculate_commissions()

        # Create commission records
        for commission_data in commission_data_list:
            Commission.objects.create(
                transaction=txn,
                agent_id=commission_data['agent_id'],
                level=commission_data['level'],
                commission_rate=commission_data['rate'],
                commission_amount=commission_data['commission_amount'],
                currency=txn.currency,
                status='approved'  # Auto-approve for successful transactions
            )

        logger.info(
            f"Created {len(commission_data_list)} commissions for transaction {transaction_id}"
        )

    except Exception as e:
        logger.error(f"Error calculating commissions: {str(e)}", exc_info=True)


@shared_task
def reverse_transaction_commissions(transaction_id: str):
    """
    Reverse commissions for a refunded transaction

    Args:
        transaction_id: Transaction UUID as string
    """
    try:
        from apps.transactions.models import Transaction
        from apps.commissions.models import Commission

        txn = Transaction.objects.get(pk=transaction_id)

        # Mark all unpaid commissions as cancelled
        Commission.objects.filter(
            transaction=txn,
            status__in=['pending', 'approved']
        ).update(status='cancelled')

        logger.info(f"Reversed commissions for transaction {transaction_id}")

    except Exception as e:
        logger.error(f"Error reversing commissions: {str(e)}", exc_info=True)


@shared_task(bind=True, max_retries=3, default_retry_delay=600)
def process_stripe_payout(self, commission_payment_id: str):
    """
    Process commission payment via Stripe payout

    Args:
        commission_payment_id: CommissionPayment UUID as string
    """
    try:
        from apps.commissions.models import CommissionPayment
        from apps.payments.models import StripePayout
        from apps.payments.services import StripeService

        commission_payment = CommissionPayment.objects.get(pk=commission_payment_id)

        # Check if already processed
        if hasattr(commission_payment, 'stripe_payout'):
            logger.warning(
                f"Commission payment {commission_payment_id} already has a payout"
            )
            return

        # Create Stripe payout
        payout = StripeService.create_payout(
            amount=commission_payment.total_amount,
            currency=commission_payment.currency.lower(),
            description=f"Commission payment {commission_payment.payment_number}",
            metadata={
                'commission_payment_id': str(commission_payment.id),
                'agent_id': str(commission_payment.agent.id),
                'payment_number': commission_payment.payment_number
            },
            idempotency_key=f"payout_{commission_payment.id}"
        )

        # Create StripePayout record
        StripePayout.objects.create(
            commission_payment=commission_payment,
            stripe_payout_id=payout.id,
            amount=commission_payment.total_amount,
            currency=commission_payment.currency,
            status='pending',
            arrival_date=timezone.datetime.fromtimestamp(
                payout.arrival_date,
                tz=timezone.utc
            ).date() if payout.arrival_date else None,
            metadata={
                'stripe_payout': payout.to_dict()
            }
        )

        # Update commission payment status
        commission_payment.status = 'processing'
        commission_payment.save()

        logger.info(f"Created Stripe payout {payout.id} for {commission_payment_id}")

    except Exception as e:
        logger.error(f"Error processing payout: {str(e)}", exc_info=True)
        raise self.retry(exc=e)


@shared_task
def create_subscription_renewal_transaction(
    subscription_id: str,
    invoice_id: str,
    amount: str
):
    """
    Create transaction for subscription renewal

    Args:
        subscription_id: Subscription UUID as string
        invoice_id: Stripe invoice ID
        amount: Payment amount as string
    """
    try:
        from apps.subscriptions.models import Subscription
        from apps.transactions.models import Transaction

        subscription = Subscription.objects.get(pk=subscription_id)

        # Create renewal transaction
        txn = Transaction.objects.create(
            transaction_number=f"TXN-SUB-{invoice_id[-8:]}",
            customer=subscription.customer,
            user=subscription.user,
            subscription=subscription,
            product=subscription.product,
            transaction_type='subscription_charge',
            status='completed',
            currency=subscription.currency,
            subtotal=Decimal(amount),
            total_amount=Decimal(amount),
            net_amount=Decimal(amount),
            payment_method='card',
            payment_gateway='stripe',
            gateway_transaction_id=invoice_id,
            referred_by_agent=subscription.referred_by_agent,
            referral_chain=subscription.customer.referral_chain if hasattr(
                subscription.customer, 'referral_chain'
            ) else [],
            completed_at=timezone.now()
        )

        # Populate commission rates
        txn.populate_commission_rates()
        txn.save()

        # Calculate commissions
        calculate_transaction_commissions.delay(str(txn.id))

        logger.info(f"Created renewal transaction {txn.id} for subscription {subscription_id}")

    except Exception as e:
        logger.error(f"Error creating renewal transaction: {str(e)}", exc_info=True)


@shared_task
def send_payment_failed_notification(stripe_payment_id: str):
    """
    Send notification when payment fails

    Args:
        stripe_payment_id: StripePayment UUID as string
    """
    try:
        from apps.payments.models import StripePayment
        from django.core.mail import send_mail
        from django.conf import settings

        stripe_payment = StripePayment.objects.get(pk=stripe_payment_id)

        if stripe_payment.customer.user:
            user = stripe_payment.customer.user
            send_mail(
                subject='Payment Failed',
                message=f'''
                Dear {user.get_full_name()},

                Your payment of {stripe_payment.amount} {stripe_payment.currency.upper()} has failed.

                Reason: {stripe_payment.error_message}

                Please update your payment method and try again.

                Best regards,
                ReAnalytics & Consulting Team
                ''',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False
            )

            logger.info(f"Sent payment failed notification to {user.email}")

    except Exception as e:
        logger.error(f"Error sending payment failed notification: {str(e)}", exc_info=True)


@shared_task
def send_dispute_alert(stripe_payment_id: str, dispute_data: Dict[str, Any]):
    """
    Send alert when dispute is created

    Args:
        stripe_payment_id: StripePayment UUID as string
        dispute_data: Dispute data from Stripe
    """
    try:
        from apps.payments.models import StripePayment
        from django.core.mail import send_mail
        from django.conf import settings

        stripe_payment = StripePayment.objects.get(pk=stripe_payment_id)

        # Send to admin
        admin_email = getattr(settings, 'ADMIN_EMAIL', settings.DEFAULT_FROM_EMAIL)

        send_mail(
            subject=f'URGENT: Dispute Created for Payment {stripe_payment.stripe_payment_intent_id}',
            message=f'''
            A dispute has been created for payment {stripe_payment.stripe_payment_intent_id}.

            Amount: {stripe_payment.amount} {stripe_payment.currency.upper()}
            Reason: {dispute_data.get('reason', 'N/A')}
            Status: {dispute_data.get('status', 'N/A')}

            Please review this dispute immediately in the Stripe dashboard.
            ''',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[admin_email],
            fail_silently=False
        )

        logger.info(f"Sent dispute alert for payment {stripe_payment_id}")

    except Exception as e:
        logger.error(f"Error sending dispute alert: {str(e)}", exc_info=True)


@shared_task
def send_dunning_email(subscription_id: str, dunning_level: int):
    """
    Send dunning email for failed subscription payment

    Args:
        subscription_id: Subscription UUID as string
        dunning_level: Current dunning level (0-5)
    """
    try:
        from apps.subscriptions.models import Subscription
        from django.core.mail import send_mail
        from django.conf import settings

        subscription = Subscription.objects.get(pk=subscription_id)

        if subscription.user:
            user = subscription.user

            # Different messages based on dunning level
            messages = {
                1: "Your recent subscription payment failed. Please update your payment method.",
                2: "This is a reminder that your subscription payment has failed. Please update your payment method to avoid service interruption.",
                3: "URGENT: Your subscription payment has failed multiple times. Your subscription will be suspended if payment is not received.",
                4: "FINAL NOTICE: Your subscription will be canceled if payment is not received within 48 hours.",
                5: "Your subscription has been canceled due to repeated payment failures."
            }

            message = messages.get(dunning_level, messages[1])

            send_mail(
                subject=f'Subscription Payment {"Failed" if dunning_level < 5 else "Canceled"}',
                message=f'''
                Dear {user.get_full_name()},

                {message}

                Subscription: {subscription.product.name}
                Amount: {subscription.amount} {subscription.currency}

                Please log in to update your payment method.

                Best regards,
                ReAnalytics & Consulting Team
                ''',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False
            )

            logger.info(f"Sent dunning level {dunning_level} email to {user.email}")

    except Exception as e:
        logger.error(f"Error sending dunning email: {str(e)}", exc_info=True)


@shared_task
def send_renewal_reminder(subscription_id: str):
    """
    Send renewal reminder 7 days before renewal

    Args:
        subscription_id: Subscription UUID as string
    """
    try:
        from apps.subscriptions.models import Subscription
        from django.core.mail import send_mail
        from django.conf import settings

        subscription = Subscription.objects.get(pk=subscription_id)

        if subscription.user:
            user = subscription.user

            send_mail(
                subject='Upcoming Subscription Renewal',
                message=f'''
                Dear {user.get_full_name()},

                Your subscription for {subscription.product.name} will be renewed in 7 days.

                Renewal Amount: {subscription.amount} {subscription.currency}
                Renewal Date: {subscription.next_billing_date.strftime('%B %d, %Y')}

                Your payment method ending in {subscription.payment_method[-4:] if subscription.payment_method else 'N/A'} will be charged.

                If you wish to cancel or modify your subscription, please log in to your account.

                Best regards,
                ReAnalytics & Consulting Team
                ''',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False
            )

            logger.info(f"Sent renewal reminder to {user.email}")

    except Exception as e:
        logger.error(f"Error sending renewal reminder: {str(e)}", exc_info=True)


@shared_task
def send_payout_confirmation(commission_payment_id: str):
    """
    Send payout confirmation to agent

    Args:
        commission_payment_id: CommissionPayment UUID as string
    """
    try:
        from apps.commissions.models import CommissionPayment
        from django.core.mail import send_mail
        from django.conf import settings

        commission_payment = CommissionPayment.objects.get(pk=commission_payment_id)
        agent = commission_payment.agent

        if agent.user:
            send_mail(
                subject='Commission Payment Processed',
                message=f'''
                Dear {agent.user.get_full_name()},

                Your commission payment has been successfully processed.

                Payment Number: {commission_payment.payment_number}
                Amount: {commission_payment.total_amount} {commission_payment.currency}
                Payment Method: {commission_payment.payment_method}

                The funds should arrive in your account within 2-5 business days.

                Thank you for being a valued partner!

                Best regards,
                ReAnalytics & Consulting Team
                ''',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[agent.user.email],
                fail_silently=False
            )

            logger.info(f"Sent payout confirmation to {agent.user.email}")

    except Exception as e:
        logger.error(f"Error sending payout confirmation: {str(e)}", exc_info=True)


@shared_task
def send_payout_failure_alert(commission_payment_id: str):
    """
    Send alert when payout fails

    Args:
        commission_payment_id: CommissionPayment UUID as string
    """
    try:
        from apps.commissions.models import CommissionPayment
        from django.core.mail import send_mail
        from django.conf import settings

        commission_payment = CommissionPayment.objects.get(pk=commission_payment_id)

        # Send to admin
        admin_email = getattr(settings, 'ADMIN_EMAIL', settings.DEFAULT_FROM_EMAIL)

        send_mail(
            subject=f'URGENT: Payout Failed for {commission_payment.payment_number}',
            message=f'''
            A payout has failed for commission payment {commission_payment.payment_number}.

            Agent: {commission_payment.agent.agent_code}
            Amount: {commission_payment.total_amount} {commission_payment.currency}

            Please review and resolve this issue immediately.
            ''',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[admin_email],
            fail_silently=False
        )

        logger.info(f"Sent payout failure alert for {commission_payment_id}")

    except Exception as e:
        logger.error(f"Error sending payout failure alert: {str(e)}", exc_info=True)


@shared_task
def sync_stripe_customer(user_id: str):
    """
    Sync user data to Stripe customer

    Args:
        user_id: User UUID as string
    """
    try:
        from apps.users.models import User
        from apps.payments.models import StripeCustomer
        from apps.payments.services import StripeService

        user = User.objects.get(pk=user_id)

        if hasattr(user, 'stripe_customer'):
            # Update existing customer
            stripe_customer = user.stripe_customer
            StripeService.update_customer(
                customer_id=stripe_customer.stripe_customer_id,
                email=user.email,
                name=user.get_full_name(),
                phone=user.phone_number if hasattr(user, 'phone_number') else None
            )

            logger.info(f"Updated Stripe customer for user {user_id}")
        else:
            # Create new customer
            customer = StripeService.create_customer(
                email=user.email,
                name=user.get_full_name(),
                phone=user.phone_number if hasattr(user, 'phone_number') else None,
                metadata={
                    'user_id': str(user.id)
                }
            )

            StripeCustomer.objects.create(
                user=user,
                stripe_customer_id=customer.id,
                email=user.email
            )

            logger.info(f"Created Stripe customer for user {user_id}")

    except Exception as e:
        logger.error(f"Error syncing Stripe customer: {str(e)}", exc_info=True)
