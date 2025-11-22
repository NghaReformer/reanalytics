"""
Signals for payment models
Handles automatic syncing and updates
"""

import logging
from django.db.models.signals import post_save
from django.dispatch import receiver
from apps.users.models import User

logger = logging.getLogger(__name__)


@receiver(post_save, sender=User)
def sync_stripe_customer_on_user_update(sender, instance, created, **kwargs):
    """
    Sync Stripe customer when user is created or updated

    Args:
        sender: The model class (User)
        instance: The actual instance being saved
        created: Boolean indicating if this is a new instance
        kwargs: Additional keyword arguments
    """
    # Only sync if user has email
    if not instance.email:
        return

    # Skip if this is a new user (will be synced on first payment)
    if created:
        logger.info(f"New user created: {instance.email}. Stripe customer will be created on first payment.")
        return

    # If user already has Stripe customer, sync updates
    if hasattr(instance, 'stripe_customer'):
        from apps.payments.tasks import sync_stripe_customer
        sync_stripe_customer.delay(str(instance.id))
        logger.info(f"Scheduled Stripe customer sync for user {instance.email}")
