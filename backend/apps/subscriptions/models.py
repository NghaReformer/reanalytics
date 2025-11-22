"""
Subscription models for ReAnalytics & Consulting
"""

import uuid
from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.utils import timezone


class Subscription(models.Model):
    """
    Customer subscriptions with payment status tracking and auto-renewal.
    Tracks recurring payments for products/services.
    """

    STATUS_CHOICES = [
        ('active', 'Active'),
        ('cancelled', 'Cancelled'),
        ('expired', 'Expired'),
        ('suspended', 'Suspended'),
        ('past_due', 'Past Due'),
        ('trial', 'Trial Period'),
        ('pending', 'Pending Activation'),
    ]

    BILLING_PERIOD_CHOICES = [
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('annual', 'Annual'),
        ('custom', 'Custom'),
    ]

    CANCELLATION_REASON_CHOICES = [
        ('customer_request', 'Customer Request'),
        ('payment_failure', 'Payment Failure'),
        ('no_longer_needed', 'No Longer Needed'),
        ('too_expensive', 'Too Expensive'),
        ('switching_provider', 'Switching to Another Provider'),
        ('other', 'Other'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    subscription_number = models.CharField(
        _('subscription number'),
        max_length=50,
        unique=True,
        db_index=True,
        help_text='Unique subscription identifier'
    )

    # Core relationships
    customer = models.ForeignKey(
        'customers.Customer',
        on_delete=models.PROTECT,
        related_name='subscriptions',
        verbose_name=_('customer')
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='subscriptions',
        verbose_name=_('user')
    )
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.PROTECT,
        related_name='subscriptions',
        verbose_name=_('product')
    )
    product_price = models.ForeignKey(
        'products.ProductPrice',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='subscriptions',
        verbose_name=_('product price'),
        help_text='Price snapshot at time of subscription'
    )

    # Status
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        db_index=True
    )

    # Billing cycle
    billing_period = models.CharField(
        _('billing period'),
        max_length=20,
        choices=BILLING_PERIOD_CHOICES,
        default='monthly'
    )
    billing_interval_days = models.IntegerField(
        _('billing interval (days)'),
        null=True,
        blank=True,
        help_text='For custom billing periods'
    )

    # Dates
    start_date = models.DateTimeField(
        _('start date'),
        help_text='Subscription activation date'
    )
    end_date = models.DateTimeField(
        _('end date'),
        null=True,
        blank=True,
        help_text='Subscription end date (null for ongoing)'
    )
    next_billing_date = models.DateTimeField(
        _('next billing date'),
        null=True,
        blank=True,
        db_index=True,
        help_text='Next scheduled billing date'
    )
    last_billing_date = models.DateTimeField(
        _('last billing date'),
        null=True,
        blank=True,
        help_text='Most recent successful billing date'
    )
    current_period_start = models.DateTimeField(
        _('current period start'),
        null=True,
        blank=True
    )
    current_period_end = models.DateTimeField(
        _('current period end'),
        null=True,
        blank=True
    )

    # Trial period
    trial_start_date = models.DateTimeField(
        _('trial start date'),
        null=True,
        blank=True
    )
    trial_end_date = models.DateTimeField(
        _('trial end date'),
        null=True,
        blank=True
    )
    is_trial_active = models.BooleanField(
        _('trial active'),
        default=False
    )

    # Pricing snapshot (at subscription creation)
    currency = models.CharField(
        _('currency'),
        max_length=3,
        default='USD'
    )
    amount = models.DecimalField(
        _('amount'),
        max_digits=10,
        decimal_places=2,
        help_text='Subscription amount per billing period'
    )
    setup_fee = models.DecimalField(
        _('setup fee'),
        max_digits=10,
        decimal_places=2,
        default=0
    )
    trial_amount = models.DecimalField(
        _('trial amount'),
        max_digits=10,
        decimal_places=2,
        default=0
    )

    # Auto-renewal
    auto_renewal_enabled = models.BooleanField(
        _('auto-renewal enabled'),
        default=True
    )
    renewal_count = models.IntegerField(
        _('renewal count'),
        default=0,
        help_text='Number of successful renewals'
    )

    # Cancellation
    cancelled_at = models.DateTimeField(
        _('cancelled at'),
        null=True,
        blank=True
    )
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cancelled_subscriptions',
        verbose_name=_('cancelled by')
    )
    cancellation_reason = models.CharField(
        _('cancellation reason'),
        max_length=50,
        choices=CANCELLATION_REASON_CHOICES,
        blank=True
    )
    cancellation_notes = models.TextField(
        _('cancellation notes'),
        blank=True
    )
    cancel_at_period_end = models.BooleanField(
        _('cancel at period end'),
        default=False,
        help_text='If true, subscription continues until end of current period'
    )

    # Dunning management (failed payment handling)
    failed_payment_count = models.IntegerField(
        _('failed payment count'),
        default=0
    )
    last_failed_payment_date = models.DateTimeField(
        _('last failed payment date'),
        null=True,
        blank=True
    )
    next_retry_date = models.DateTimeField(
        _('next retry date'),
        null=True,
        blank=True,
        help_text='Next scheduled payment retry date'
    )
    dunning_level = models.IntegerField(
        _('dunning level'),
        default=0,
        help_text='Escalation level for failed payments (0-5)'
    )

    # Payment tracking
    total_paid = models.DecimalField(
        _('total paid'),
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text='Total amount successfully paid'
    )
    outstanding_balance = models.DecimalField(
        _('outstanding balance'),
        max_digits=10,
        decimal_places=2,
        default=0
    )

    # Payment method
    payment_method = models.CharField(
        _('payment method'),
        max_length=50,
        blank=True
    )
    payment_gateway = models.CharField(
        _('payment gateway'),
        max_length=50,
        blank=True
    )
    gateway_subscription_id = models.CharField(
        _('gateway subscription ID'),
        max_length=255,
        blank=True,
        help_text='External subscription ID from payment gateway'
    )

    # QuickBooks integration
    quickbooks_subscription_id = models.CharField(
        _('QuickBooks subscription ID'),
        max_length=100,
        blank=True
    )
    quickbooks_synced_at = models.DateTimeField(
        _('QuickBooks synced at'),
        null=True,
        blank=True
    )

    # Referral information (snapshot at creation)
    referred_by_agent = models.ForeignKey(
        'agents.Agent',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='subscriptions',
        verbose_name=_('referred by agent')
    )

    # Notifications
    next_billing_notification_sent = models.BooleanField(
        _('next billing notification sent'),
        default=False
    )
    expiry_notification_sent = models.BooleanField(
        _('expiry notification sent'),
        default=False
    )

    # Metadata
    metadata = models.JSONField(
        _('metadata'),
        default=dict,
        blank=True,
        help_text='Additional flexible data'
    )
    notes = models.TextField(
        _('notes'),
        blank=True
    )

    # Timestamps
    created_at = models.DateTimeField(
        _('created at'),
        auto_now_add=True,
        db_index=True
    )
    updated_at = models.DateTimeField(
        _('updated at'),
        auto_now=True
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_subscriptions',
        verbose_name=_('created by')
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='updated_subscriptions',
        verbose_name=_('updated by')
    )

    class Meta:
        db_table = 'subscriptions'
        verbose_name = _('subscription')
        verbose_name_plural = _('subscriptions')
        indexes = [
            models.Index(fields=['subscription_number']),
            models.Index(fields=['customer']),
            models.Index(fields=['user']),
            models.Index(fields=['product']),
            models.Index(fields=['status']),
            models.Index(fields=['next_billing_date']),
            models.Index(fields=['referred_by_agent']),
            models.Index(fields=['created_at']),
            # Composite indexes for common queries (CRITICAL FOR PERFORMANCE)
            models.Index(fields=['customer', 'status'], name='sub_customer_status_idx'),
            models.Index(fields=['status', 'next_billing_date'], name='sub_status_billing_idx'),
            models.Index(fields=['status', 'created_at'], name='sub_status_created_idx'),
            models.Index(fields=['referred_by_agent', 'status'], name='sub_agent_status_idx'),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.subscription_number} - {self.customer.get_full_name()} - {self.product.name}"

    def is_active(self):
        """Check if subscription is currently active"""
        return self.status == 'active' and (
            self.end_date is None or self.end_date > timezone.now()
        )

    def is_past_due(self):
        """Check if subscription is past due"""
        return self.status == 'past_due' or (
            self.failed_payment_count > 0 and
            self.outstanding_balance > 0
        )

    def days_until_next_billing(self):
        """Calculate days until next billing"""
        if not self.next_billing_date:
            return None
        delta = self.next_billing_date - timezone.now()
        return delta.days

    def should_retry_payment(self):
        """Determine if payment should be retried"""
        if not self.next_retry_date:
            return False
        return timezone.now() >= self.next_retry_date and self.failed_payment_count < 5

    def increment_dunning_level(self):
        """Increment dunning level for failed payment"""
        self.failed_payment_count += 1
        self.dunning_level = min(self.dunning_level + 1, 5)
        self.last_failed_payment_date = timezone.now()

        # Calculate next retry date (exponential backoff)
        retry_days = 2 ** self.dunning_level  # 2, 4, 8, 16, 32 days
        self.next_retry_date = timezone.now() + timezone.timedelta(days=retry_days)

        if self.failed_payment_count >= 3:
            self.status = 'past_due'


class SubscriptionEvent(models.Model):
    """
    Audit trail for subscription lifecycle events
    """

    EVENT_TYPE_CHOICES = [
        ('created', 'Created'),
        ('activated', 'Activated'),
        ('renewed', 'Renewed'),
        ('payment_succeeded', 'Payment Succeeded'),
        ('payment_failed', 'Payment Failed'),
        ('cancelled', 'Cancelled'),
        ('suspended', 'Suspended'),
        ('reactivated', 'Reactivated'),
        ('expired', 'Expired'),
        ('trial_started', 'Trial Started'),
        ('trial_ended', 'Trial Ended'),
        ('upgraded', 'Upgraded'),
        ('downgraded', 'Downgraded'),
    ]

    id = models.AutoField(primary_key=True)
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.CASCADE,
        related_name='events',
        verbose_name=_('subscription')
    )
    event_type = models.CharField(
        _('event type'),
        max_length=50,
        choices=EVENT_TYPE_CHOICES,
        db_index=True
    )
    description = models.TextField(
        _('description'),
        blank=True
    )

    # Event details
    old_value = models.JSONField(
        _('old value'),
        null=True,
        blank=True,
        help_text='Previous state before event'
    )
    new_value = models.JSONField(
        _('new value'),
        null=True,
        blank=True,
        help_text='New state after event'
    )

    # Related transaction
    transaction = models.ForeignKey(
        'transactions.Transaction',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='subscription_events',
        verbose_name=_('transaction')
    )

    # Metadata
    metadata = models.JSONField(
        _('metadata'),
        default=dict,
        blank=True
    )

    # Timestamps
    created_at = models.DateTimeField(
        _('created at'),
        auto_now_add=True,
        db_index=True
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='subscription_events',
        verbose_name=_('created by')
    )

    class Meta:
        db_table = 'subscription_events'
        verbose_name = _('subscription event')
        verbose_name_plural = _('subscription events')
        indexes = [
            models.Index(fields=['subscription']),
            models.Index(fields=['event_type']),
            models.Index(fields=['created_at']),
            models.Index(fields=['subscription', 'event_type']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.subscription.subscription_number} - {self.event_type} - {self.created_at.strftime('%Y-%m-%d')}"
