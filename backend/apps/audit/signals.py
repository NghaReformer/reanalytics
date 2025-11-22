"""
Signal handlers for automatic audit logging.

These signals automatically create audit logs when certain models
are created, updated, or deleted.
"""
from django.db.models.signals import post_save, pre_save, post_delete
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.contrib.auth.signals import (
    user_logged_in,
    user_logged_out,
    user_login_failed,
)

from apps.audit.services import AuditLogger
from apps.audit.utils import extract_model_fields
from apps.audit.context import get_current_request

User = get_user_model()

# Store old values in thread-local storage for change tracking
import threading
_thread_locals = threading.local()


def get_old_instance(instance):
    """Get old instance values from thread-local storage."""
    key = f"old_{instance.__class__.__name__}_{instance.pk}"
    return getattr(_thread_locals, key, None)


def set_old_instance(instance, values):
    """Store old instance values in thread-local storage."""
    key = f"old_{instance.__class__.__name__}_{instance.pk}"
    setattr(_thread_locals, key, values)


# ============================================================================
# Authentication Signals
# ============================================================================

@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    """Log successful user login."""
    AuditLogger.log(
        action='user.login',
        user=user,
        request=request,
        metadata={
            'login_method': 'standard',
        },
        severity='info',
    )


@receiver(user_logged_out)
def log_user_logout(sender, request, user, **kwargs):
    """Log user logout."""
    AuditLogger.log(
        action='user.logout',
        user=user,
        request=request,
        severity='info',
    )


@receiver(user_login_failed)
def log_login_failed(sender, credentials, request, **kwargs):
    """Log failed login attempt."""
    # Extract username/email from credentials
    identifier = credentials.get('username') or credentials.get('email', 'unknown')

    AuditLogger.log(
        action='user.login_failed',
        user=None,
        request=request,
        metadata={
            'attempted_username': identifier,
        },
        severity='warning',
        success=False,
    )


# ============================================================================
# Transaction Signals
# ============================================================================

@receiver(pre_save, sender='transactions.Transaction')
def transaction_pre_save(sender, instance, **kwargs):
    """Store old transaction values before save."""
    if instance.pk:
        try:
            old_instance = sender.objects.get(pk=instance.pk)
            old_values = extract_model_fields(
                old_instance,
                ['status', 'amount', 'discount_amount', 'total_amount']
            )
            set_old_instance(instance, old_values)
        except sender.DoesNotExist:
            pass


@receiver(post_save, sender='transactions.Transaction')
def log_transaction_changes(sender, instance, created, **kwargs):
    """Log transaction creation and updates."""
    request = get_current_request()

    if created:
        AuditLogger.log(
            action='transaction.created',
            user=instance.customer.user if hasattr(instance, 'customer') else None,
            resource=instance,
            new_values=extract_model_fields(
                instance,
                ['status', 'amount', 'discount_amount', 'total_amount']
            ),
            request=request,
            metadata={
                'customer_id': str(instance.customer.id) if hasattr(instance, 'customer') else None,
                'product_id': str(instance.product.id) if hasattr(instance, 'product') else None,
            },
            severity='info',
        )
    else:
        old_values = get_old_instance(instance)
        new_values = extract_model_fields(
            instance,
            ['status', 'amount', 'discount_amount', 'total_amount']
        )

        # Determine action based on status change
        action = 'transaction.updated'
        if old_values and old_values.get('status') != new_values.get('status'):
            status = new_values.get('status')
            if status == 'completed':
                action = 'transaction.completed'
            elif status == 'refunded':
                action = 'transaction.refunded'
            elif status == 'failed':
                action = 'transaction.failed'
            elif status == 'cancelled':
                action = 'transaction.cancelled'

        AuditLogger.log(
            action=action,
            user=instance.customer.user if hasattr(instance, 'customer') else None,
            resource=instance,
            old_values=old_values,
            new_values=new_values,
            request=request,
            severity='info',
        )


# ============================================================================
# Commission Signals
# ============================================================================

@receiver(pre_save, sender='commissions.Commission')
def commission_pre_save(sender, instance, **kwargs):
    """Store old commission values before save."""
    if instance.pk:
        try:
            old_instance = sender.objects.get(pk=instance.pk)
            old_values = extract_model_fields(
                old_instance,
                ['status', 'amount', 'tier', 'is_paid']
            )
            set_old_instance(instance, old_values)
        except sender.DoesNotExist:
            pass


@receiver(post_save, sender='commissions.Commission')
def log_commission_changes(sender, instance, created, **kwargs):
    """Log commission creation and status changes."""
    request = get_current_request()

    if created:
        AuditLogger.log(
            action='commission.created',
            user=None,  # System generated
            resource=instance,
            new_values=extract_model_fields(
                instance,
                ['status', 'amount', 'tier', 'is_paid']
            ),
            request=request,
            metadata={
                'agent_id': str(instance.agent.id) if hasattr(instance, 'agent') else None,
                'transaction_id': str(instance.transaction.id) if hasattr(instance, 'transaction') else None,
            },
            severity='info',
        )
    else:
        old_values = get_old_instance(instance)
        new_values = extract_model_fields(
            instance,
            ['status', 'amount', 'tier', 'is_paid']
        )

        # Determine action based on status change
        action = 'commission.updated'
        severity = 'info'

        if old_values:
            # Status changed
            if old_values.get('status') != new_values.get('status'):
                status = new_values.get('status')
                if status == 'approved':
                    action = 'commission.approved'
                elif status == 'rejected':
                    action = 'commission.rejected'

            # Payment status changed
            if not old_values.get('is_paid') and new_values.get('is_paid'):
                action = 'commission.paid'
                severity = 'warning'  # Financial transaction

        AuditLogger.log(
            action=action,
            user=getattr(request, 'user', None) if request else None,
            resource=instance,
            old_values=old_values,
            new_values=new_values,
            request=request,
            severity=severity,
        )


# ============================================================================
# Agent Signals
# ============================================================================

@receiver(pre_save, sender='agents.Agent')
def agent_pre_save(sender, instance, **kwargs):
    """Store old agent values before save."""
    if instance.pk:
        try:
            old_instance = sender.objects.get(pk=instance.pk)
            old_values = extract_model_fields(
                old_instance,
                ['status', 'tier', 'commission_rate', 'payment_email', 'bank_account_number']
            )
            set_old_instance(instance, old_values)
        except sender.DoesNotExist:
            pass


@receiver(post_save, sender='agents.Agent')
def log_agent_changes(sender, instance, created, **kwargs):
    """Log agent creation and status changes."""
    request = get_current_request()

    if created:
        AuditLogger.log(
            action='agent.created',
            user=instance.user if hasattr(instance, 'user') else None,
            resource=instance,
            new_values=extract_model_fields(
                instance,
                ['status', 'tier', 'commission_rate']
            ),
            request=request,
            severity='info',
        )
    else:
        old_values = get_old_instance(instance)
        new_values = extract_model_fields(
            instance,
            ['status', 'tier', 'commission_rate', 'payment_email', 'bank_account_number']
        )

        # Determine action based on changes
        action = 'agent.updated'
        severity = 'info'

        if old_values:
            # Status changed
            if old_values.get('status') != new_values.get('status'):
                status = new_values.get('status')
                if status == 'approved':
                    action = 'agent.approved'
                    severity = 'warning'
                elif status == 'rejected':
                    action = 'agent.rejected'
                    severity = 'warning'
                elif status == 'suspended':
                    action = 'agent.suspended'
                    severity = 'warning'
                elif status == 'terminated':
                    action = 'agent.terminated'
                    severity = 'critical'

            # Payment info changed
            if (old_values.get('payment_email') != new_values.get('payment_email') or
                old_values.get('bank_account_number') != new_values.get('bank_account_number')):
                action = 'agent.payment_info_changed'
                severity = 'warning'

            # Tier changed
            if old_values.get('tier') != new_values.get('tier'):
                action = 'agent.tier_changed'
                severity = 'warning'

        AuditLogger.log(
            action=action,
            user=getattr(request, 'user', None) if request else None,
            resource=instance,
            old_values=old_values,
            new_values=new_values,
            request=request,
            severity=severity,
        )


# ============================================================================
# Payment Signals
# ============================================================================

@receiver(post_save, sender='payments.StripePayout')
def log_stripe_payout_changes(sender, instance, created, **kwargs):
    """Log Stripe payout creation and status changes."""
    request = get_current_request()

    if created:
        AuditLogger.log(
            action='payout.created',
            user=getattr(request, 'user', None) if request else None,
            resource=instance,
            new_values=extract_model_fields(
                instance,
                ['status', 'amount', 'payment_method']
            ),
            request=request,
            metadata={
                'agent_id': str(instance.agent.id) if hasattr(instance, 'agent') else None,
                'amount': float(instance.amount) if hasattr(instance, 'amount') else None,
                'payout_type': 'stripe',
            },
            severity='warning',  # Financial transaction
        )


@receiver(post_save, sender='payments.PayPalPayout')
def log_paypal_payout_changes(sender, instance, created, **kwargs):
    """Log PayPal payout creation and status changes."""
    request = get_current_request()

    if created:
        AuditLogger.log(
            action='payout.created',
            user=getattr(request, 'user', None) if request else None,
            resource=instance,
            new_values=extract_model_fields(
                instance,
                ['status', 'amount', 'payment_method']
            ),
            request=request,
            metadata={
                'agent_id': str(instance.agent.id) if hasattr(instance, 'agent') else None,
                'amount': float(instance.amount) if hasattr(instance, 'amount') else None,
                'payout_type': 'paypal',
            },
            severity='warning',  # Financial transaction
        )


# ============================================================================
# User Signals
# ============================================================================

@receiver(pre_save, sender=User)
def user_pre_save(sender, instance, **kwargs):
    """Store old user values before save."""
    if instance.pk:
        try:
            old_instance = sender.objects.get(pk=instance.pk)
            old_values = extract_model_fields(
                old_instance,
                ['email', 'is_active', 'is_staff', 'is_superuser']
            )
            set_old_instance(instance, old_values)
        except sender.DoesNotExist:
            pass


@receiver(post_save, sender=User)
def log_user_changes(sender, instance, created, **kwargs):
    """Log user creation and profile changes."""
    request = get_current_request()

    if created:
        AuditLogger.log(
            action='user.created',
            user=instance,
            resource=instance,
            new_values=extract_model_fields(
                instance,
                ['email', 'is_active', 'is_staff', 'is_superuser']
            ),
            request=request,
            severity='info',
        )
    else:
        old_values = get_old_instance(instance)
        new_values = extract_model_fields(
            instance,
            ['email', 'is_active', 'is_staff', 'is_superuser']
        )

        # Determine action based on changes
        action = 'user.updated'
        severity = 'info'

        if old_values:
            # Email changed
            if old_values.get('email') != new_values.get('email'):
                action = 'user.email_changed'
                severity = 'warning'

            # Role changed
            if (old_values.get('is_staff') != new_values.get('is_staff') or
                old_values.get('is_superuser') != new_values.get('is_superuser')):
                action = 'user.role_changed'
                severity = 'critical'

        # Only log if there are actual changes
        if old_values and old_values != new_values:
            AuditLogger.log(
                action=action,
                user=instance,
                resource=instance,
                old_values=old_values,
                new_values=new_values,
                request=request,
                severity=severity,
            )


@receiver(post_delete, sender=User)
def log_user_deletion(sender, instance, **kwargs):
    """Log user deletion."""
    request = get_current_request()

    AuditLogger.log(
        action='user.deleted',
        user=None,  # User is being deleted
        old_values={
            'email': instance.email,
            'id': str(instance.pk),
        },
        request=request,
        metadata={
            'deleted_user_email': instance.email,
        },
        severity='critical',
    )


# ============================================================================
# Subscription Signals
# ============================================================================

@receiver(post_save, sender='subscriptions.Subscription')
def log_subscription_changes(sender, instance, created, **kwargs):
    """Log subscription creation and status changes."""
    request = get_current_request()

    if created:
        AuditLogger.log(
            action='subscription.created',
            user=instance.customer.user if hasattr(instance, 'customer') else None,
            resource=instance,
            new_values=extract_model_fields(
                instance,
                ['status', 'plan', 'start_date', 'end_date']
            ),
            request=request,
            severity='info',
        )
