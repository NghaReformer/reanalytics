"""
Payment models for Stripe integration
Tracks customers, payments, subscriptions, webhooks, and payouts
"""

import uuid
from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.utils import timezone


class StripeCustomer(models.Model):
    """
    Maps ReAnalytics users/customers to Stripe customers
    Maintains the relationship between local and Stripe customer IDs
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # User relationship
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='stripe_customer',
        null=True,
        blank=True,
        verbose_name=_('user')
    )

    # Customer relationship (for non-user customers)
    customer = models.OneToOneField(
        'customers.Customer',
        on_delete=models.CASCADE,
        related_name='stripe_customer',
        null=True,
        blank=True,
        verbose_name=_('customer')
    )

    # Stripe fields
    stripe_customer_id = models.CharField(
        _('Stripe customer ID'),
        max_length=255,
        unique=True,
        db_index=True,
        help_text='Customer ID from Stripe (cus_...)'
    )
    email = models.EmailField(_('email'), max_length=255)

    default_payment_method = models.CharField(
        _('default payment method'),
        max_length=255,
        blank=True,
        help_text='Stripe payment method ID (pm_...)'
    )

    # Metadata
    metadata = models.JSONField(_('metadata'), default=dict, blank=True)

    # Timestamps
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)

    class Meta:
        db_table = 'stripe_customers'
        verbose_name = _('Stripe customer')
        verbose_name_plural = _('Stripe customers')
        indexes = [
            models.Index(fields=['stripe_customer_id']),
            models.Index(fields=['email']),
            models.Index(fields=['user']),
            models.Index(fields=['customer']),
        ]
        constraints = [
            models.CheckConstraint(
                check=(
                    models.Q(user__isnull=False, customer__isnull=True) |
                    models.Q(user__isnull=True, customer__isnull=False)
                ),
                name='stripe_customer_user_or_customer_required'
            )
        ]

    def __str__(self):
        if self.user:
            return f"{self.user.email} ({self.stripe_customer_id})"
        elif self.customer:
            return f"{self.customer.email} ({self.stripe_customer_id})"
        return self.stripe_customer_id


class StripePayment(models.Model):
    """
    Tracks individual Stripe payments
    Links to Transaction model for business logic
    """

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('requires_payment_method', 'Requires Payment Method'),
        ('requires_confirmation', 'Requires Confirmation'),
        ('requires_action', 'Requires Action'),
        ('requires_capture', 'Requires Capture'),
        ('succeeded', 'Succeeded'),
        ('canceled', 'Canceled'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
        ('partially_refunded', 'Partially Refunded'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Transaction relationship
    transaction = models.OneToOneField(
        'transactions.Transaction',
        on_delete=models.PROTECT,
        related_name='stripe_payment',
        null=True,
        blank=True,
        verbose_name=_('transaction')
    )

    # Stripe fields
    stripe_payment_intent_id = models.CharField(
        _('Stripe payment intent ID'),
        max_length=255,
        unique=True,
        db_index=True,
        help_text='Payment intent ID from Stripe (pi_...)'
    )
    stripe_charge_id = models.CharField(
        _('Stripe charge ID'),
        max_length=255,
        blank=True,
        help_text='Charge ID from Stripe (ch_...)'
    )

    # Customer
    customer = models.ForeignKey(
        StripeCustomer,
        on_delete=models.PROTECT,
        related_name='payments',
        verbose_name=_('customer')
    )

    # Payment details
    amount = models.DecimalField(
        _('amount'),
        max_digits=10,
        decimal_places=2,
        help_text='Payment amount'
    )
    currency = models.CharField(_('currency'), max_length=3, default='USD')
    status = models.CharField(
        _('status'),
        max_length=30,
        choices=STATUS_CHOICES,
        default='pending',
        db_index=True
    )

    # Payment method
    payment_method = models.CharField(
        _('payment method'),
        max_length=255,
        blank=True,
        help_text='Payment method ID (pm_...)'
    )
    payment_method_type = models.CharField(
        _('payment method type'),
        max_length=50,
        blank=True,
        help_text='Type: card, bank_transfer, etc.'
    )

    # Card details (last 4, brand, etc.) - non-sensitive
    card_brand = models.CharField(_('card brand'), max_length=50, blank=True)
    card_last4 = models.CharField(_('card last 4'), max_length=4, blank=True)
    card_exp_month = models.IntegerField(_('card exp month'), null=True, blank=True)
    card_exp_year = models.IntegerField(_('card exp year'), null=True, blank=True)

    # Refund tracking
    amount_refunded = models.DecimalField(
        _('amount refunded'),
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00')
    )
    refund_reason = models.CharField(_('refund reason'), max_length=255, blank=True)

    # Error tracking
    error_code = models.CharField(_('error code'), max_length=100, blank=True)
    error_message = models.TextField(_('error message'), blank=True)

    # Fees
    stripe_fee = models.DecimalField(
        _('Stripe fee'),
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Stripe processing fee'
    )

    # Additional data
    description = models.TextField(_('description'), blank=True)
    statement_descriptor = models.CharField(
        _('statement descriptor'),
        max_length=22,
        blank=True
    )
    receipt_url = models.URLField(_('receipt URL'), max_length=500, blank=True)

    # Metadata
    metadata = models.JSONField(_('metadata'), default=dict, blank=True)

    # Timestamps
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)
    succeeded_at = models.DateTimeField(_('succeeded at'), null=True, blank=True)
    canceled_at = models.DateTimeField(_('canceled at'), null=True, blank=True)

    class Meta:
        db_table = 'stripe_payments'
        verbose_name = _('Stripe payment')
        verbose_name_plural = _('Stripe payments')
        indexes = [
            models.Index(fields=['stripe_payment_intent_id']),
            models.Index(fields=['stripe_charge_id']),
            models.Index(fields=['customer']),
            models.Index(fields=['transaction']),
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
            models.Index(fields=['customer', 'status']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.stripe_payment_intent_id} - {self.amount} {self.currency} - {self.status}"

    def is_successful(self):
        """Check if payment was successful"""
        return self.status == 'succeeded'

    def is_refundable(self):
        """Check if payment can be refunded"""
        return (
            self.status == 'succeeded' and
            self.amount_refunded < self.amount
        )

    def remaining_refundable_amount(self):
        """Calculate remaining amount that can be refunded"""
        if not self.is_refundable():
            return Decimal('0.00')
        return self.amount - self.amount_refunded


class StripeSubscription(models.Model):
    """
    Tracks Stripe subscriptions
    Links to Subscription model for business logic
    """

    STATUS_CHOICES = [
        ('incomplete', 'Incomplete'),
        ('incomplete_expired', 'Incomplete Expired'),
        ('trialing', 'Trialing'),
        ('active', 'Active'),
        ('past_due', 'Past Due'),
        ('canceled', 'Canceled'),
        ('unpaid', 'Unpaid'),
        ('paused', 'Paused'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Subscription relationship
    subscription = models.OneToOneField(
        'subscriptions.Subscription',
        on_delete=models.PROTECT,
        related_name='stripe_subscription',
        verbose_name=_('subscription')
    )

    # Stripe fields
    stripe_subscription_id = models.CharField(
        _('Stripe subscription ID'),
        max_length=255,
        unique=True,
        db_index=True,
        help_text='Subscription ID from Stripe (sub_...)'
    )
    stripe_customer_id = models.CharField(
        _('Stripe customer ID'),
        max_length=255,
        db_index=True
    )
    stripe_price_id = models.CharField(
        _('Stripe price ID'),
        max_length=255,
        help_text='Price ID from Stripe (price_...)'
    )
    stripe_product_id = models.CharField(
        _('Stripe product ID'),
        max_length=255,
        blank=True,
        help_text='Product ID from Stripe (prod_...)'
    )

    # Status
    status = models.CharField(
        _('status'),
        max_length=30,
        choices=STATUS_CHOICES,
        default='incomplete',
        db_index=True
    )

    # Billing cycle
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

    # Cancellation
    cancel_at_period_end = models.BooleanField(
        _('cancel at period end'),
        default=False
    )
    canceled_at = models.DateTimeField(_('canceled at'), null=True, blank=True)
    cancel_at = models.DateTimeField(_('cancel at'), null=True, blank=True)
    ended_at = models.DateTimeField(_('ended at'), null=True, blank=True)

    # Trial
    trial_start = models.DateTimeField(_('trial start'), null=True, blank=True)
    trial_end = models.DateTimeField(_('trial end'), null=True, blank=True)

    # Latest invoice
    latest_invoice_id = models.CharField(
        _('latest invoice ID'),
        max_length=255,
        blank=True
    )

    # Default payment method
    default_payment_method = models.CharField(
        _('default payment method'),
        max_length=255,
        blank=True
    )

    # Metadata
    metadata = models.JSONField(_('metadata'), default=dict, blank=True)

    # Timestamps
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)

    class Meta:
        db_table = 'stripe_subscriptions'
        verbose_name = _('Stripe subscription')
        verbose_name_plural = _('Stripe subscriptions')
        indexes = [
            models.Index(fields=['stripe_subscription_id']),
            models.Index(fields=['stripe_customer_id']),
            models.Index(fields=['subscription']),
            models.Index(fields=['status']),
            models.Index(fields=['current_period_end']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.stripe_subscription_id} - {self.status}"

    def is_active(self):
        """Check if subscription is currently active"""
        return self.status in ['active', 'trialing']

    def days_until_renewal(self):
        """Calculate days until next renewal"""
        if not self.current_period_end:
            return None
        delta = self.current_period_end - timezone.now()
        return delta.days


class StripeWebhookEvent(models.Model):
    """
    Tracks all webhook events received from Stripe
    Ensures idempotent processing and debugging
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Stripe event details
    stripe_event_id = models.CharField(
        _('Stripe event ID'),
        max_length=255,
        unique=True,
        db_index=True,
        help_text='Event ID from Stripe (evt_...)'
    )
    event_type = models.CharField(
        _('event type'),
        max_length=100,
        db_index=True,
        help_text='Event type (e.g., payment_intent.succeeded)'
    )

    # Event data
    data = models.JSONField(
        _('event data'),
        help_text='Full event payload from Stripe'
    )

    # Processing status
    processed = models.BooleanField(
        _('processed'),
        default=False,
        db_index=True
    )
    processed_at = models.DateTimeField(_('processed at'), null=True, blank=True)

    # Error tracking
    error_message = models.TextField(_('error message'), blank=True)
    retry_count = models.IntegerField(_('retry count'), default=0)

    # API version
    api_version = models.CharField(_('API version'), max_length=50, blank=True)

    # Timestamps
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    stripe_created_at = models.DateTimeField(
        _('Stripe created at'),
        help_text='When Stripe created this event'
    )

    class Meta:
        db_table = 'stripe_webhook_events'
        verbose_name = _('Stripe webhook event')
        verbose_name_plural = _('Stripe webhook events')
        indexes = [
            models.Index(fields=['stripe_event_id']),
            models.Index(fields=['event_type']),
            models.Index(fields=['processed']),
            models.Index(fields=['created_at']),
            models.Index(fields=['event_type', 'processed']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.event_type} - {self.stripe_event_id}"

    def mark_processed(self):
        """Mark event as successfully processed"""
        self.processed = True
        self.processed_at = timezone.now()
        self.save(update_fields=['processed', 'processed_at'])

    def mark_failed(self, error_message):
        """Mark event as failed with error message"""
        self.error_message = error_message
        self.retry_count += 1
        self.save(update_fields=['error_message', 'retry_count'])


class StripePayout(models.Model):
    """
    Tracks Stripe payouts for commission payments
    Links to CommissionPayment model
    """

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_transit', 'In Transit'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
        ('canceled', 'Canceled'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Commission payment relationship
    commission_payment = models.OneToOneField(
        'commissions.CommissionPayment',
        on_delete=models.PROTECT,
        related_name='stripe_payout',
        null=True,
        blank=True,
        verbose_name=_('commission payment')
    )

    # Stripe fields
    stripe_payout_id = models.CharField(
        _('Stripe payout ID'),
        max_length=255,
        unique=True,
        db_index=True,
        help_text='Payout ID from Stripe (po_...)'
    )
    stripe_account_id = models.CharField(
        _('Stripe account ID'),
        max_length=255,
        blank=True,
        help_text='Connected account ID if applicable'
    )

    # Amount
    amount = models.DecimalField(
        _('amount'),
        max_digits=10,
        decimal_places=2
    )
    currency = models.CharField(_('currency'), max_length=3, default='USD')

    # Status
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        db_index=True
    )

    # Dates
    arrival_date = models.DateField(
        _('arrival date'),
        null=True,
        blank=True,
        help_text='Expected arrival date to bank account'
    )

    # Destination
    destination_type = models.CharField(
        _('destination type'),
        max_length=50,
        blank=True,
        help_text='bank_account, card, etc.'
    )
    destination_id = models.CharField(
        _('destination ID'),
        max_length=255,
        blank=True
    )

    # Bank account details (last 4 only)
    bank_last4 = models.CharField(_('bank last 4'), max_length=4, blank=True)
    bank_name = models.CharField(_('bank name'), max_length=100, blank=True)

    # Error tracking
    failure_code = models.CharField(_('failure code'), max_length=100, blank=True)
    failure_message = models.TextField(_('failure message'), blank=True)

    # Metadata
    description = models.TextField(_('description'), blank=True)
    metadata = models.JSONField(_('metadata'), default=dict, blank=True)

    # Timestamps
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)

    class Meta:
        db_table = 'stripe_payouts'
        verbose_name = _('Stripe payout')
        verbose_name_plural = _('Stripe payouts')
        indexes = [
            models.Index(fields=['stripe_payout_id']),
            models.Index(fields=['commission_payment']),
            models.Index(fields=['status']),
            models.Index(fields=['arrival_date']),
            models.Index(fields=['created_at']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.stripe_payout_id} - {self.amount} {self.currency} - {self.status}"

    def is_completed(self):
        """Check if payout is completed"""
        return self.status == 'paid'


# ==================== PAYPAL MODELS ====================


class PayPalAccount(models.Model):
    """
    Maps ReAnalytics users/customers to PayPal accounts
    Maintains the relationship between local and PayPal customer IDs
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # User relationship
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='paypal_account',
        null=True,
        blank=True,
        verbose_name=_('user')
    )

    # Customer relationship (for non-user customers)
    customer = models.OneToOneField(
        'customers.Customer',
        on_delete=models.CASCADE,
        related_name='paypal_account',
        null=True,
        blank=True,
        verbose_name=_('customer')
    )

    # PayPal fields
    paypal_customer_id = models.CharField(
        _('PayPal customer ID'),
        max_length=255,
        unique=True,
        db_index=True,
        blank=True,
        help_text='Customer ID from PayPal (if applicable)'
    )
    paypal_email = models.EmailField(
        _('PayPal email'),
        max_length=255,
        help_text='Email address associated with PayPal account'
    )
    payer_id = models.CharField(
        _('payer ID'),
        max_length=255,
        blank=True,
        db_index=True,
        help_text='PayPal payer ID'
    )

    # Account status
    verified = models.BooleanField(
        _('verified'),
        default=False,
        help_text='Whether PayPal account is verified'
    )

    # Metadata
    metadata = models.JSONField(_('metadata'), default=dict, blank=True)

    # Timestamps
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)

    class Meta:
        db_table = 'paypal_accounts'
        verbose_name = _('PayPal account')
        verbose_name_plural = _('PayPal accounts')
        indexes = [
            models.Index(fields=['paypal_customer_id']),
            models.Index(fields=['paypal_email']),
            models.Index(fields=['payer_id']),
            models.Index(fields=['user']),
            models.Index(fields=['customer']),
        ]
        constraints = [
            models.CheckConstraint(
                check=(
                    models.Q(user__isnull=False, customer__isnull=True) |
                    models.Q(user__isnull=True, customer__isnull=False)
                ),
                name='paypal_account_user_or_customer_required'
            )
        ]

    def __str__(self):
        if self.user:
            return f"{self.user.email} ({self.paypal_email})"
        elif self.customer:
            return f"{self.customer.email} ({self.paypal_email})"
        return self.paypal_email


class PayPalPayment(models.Model):
    """
    Tracks individual PayPal payments (orders and captures)
    Links to Transaction model for business logic
    """

    STATUS_CHOICES = [
        ('created', 'Created'),
        ('saved', 'Saved'),
        ('approved', 'Approved'),
        ('voided', 'Voided'),
        ('completed', 'Completed'),
        ('payer_action_required', 'Payer Action Required'),
        ('declined', 'Declined'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
        ('partially_refunded', 'Partially Refunded'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Transaction relationship
    transaction = models.OneToOneField(
        'transactions.Transaction',
        on_delete=models.PROTECT,
        related_name='paypal_payment',
        null=True,
        blank=True,
        verbose_name=_('transaction')
    )

    # PayPal fields
    paypal_order_id = models.CharField(
        _('PayPal order ID'),
        max_length=255,
        unique=True,
        db_index=True,
        help_text='Order ID from PayPal'
    )
    paypal_capture_id = models.CharField(
        _('PayPal capture ID'),
        max_length=255,
        blank=True,
        help_text='Capture ID from PayPal'
    )

    # Customer
    account = models.ForeignKey(
        PayPalAccount,
        on_delete=models.PROTECT,
        related_name='payments',
        verbose_name=_('account')
    )

    # Payment details
    amount = models.DecimalField(
        _('amount'),
        max_digits=10,
        decimal_places=2,
        help_text='Payment amount'
    )
    currency = models.CharField(_('currency'), max_length=3, default='USD')
    status = models.CharField(
        _('status'),
        max_length=30,
        choices=STATUS_CHOICES,
        default='created',
        db_index=True
    )

    # PayPal payer information
    payer_id = models.CharField(_('payer ID'), max_length=255, blank=True)
    payer_email = models.EmailField(_('payer email'), max_length=255, blank=True)
    payer_name = models.CharField(_('payer name'), max_length=255, blank=True)

    # Refund tracking
    amount_refunded = models.DecimalField(
        _('amount refunded'),
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00')
    )
    refund_reason = models.CharField(_('refund reason'), max_length=255, blank=True)

    # Error tracking
    error_code = models.CharField(_('error code'), max_length=100, blank=True)
    error_message = models.TextField(_('error message'), blank=True)

    # Fees
    paypal_fee = models.DecimalField(
        _('PayPal fee'),
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='PayPal processing fee'
    )

    # Additional data
    description = models.TextField(_('description'), blank=True)
    invoice_id = models.CharField(_('invoice ID'), max_length=255, blank=True)

    # Metadata
    metadata = models.JSONField(_('metadata'), default=dict, blank=True)

    # Timestamps
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)
    completed_at = models.DateTimeField(_('completed at'), null=True, blank=True)

    class Meta:
        db_table = 'paypal_payments'
        verbose_name = _('PayPal payment')
        verbose_name_plural = _('PayPal payments')
        indexes = [
            models.Index(fields=['paypal_order_id']),
            models.Index(fields=['paypal_capture_id']),
            models.Index(fields=['account']),
            models.Index(fields=['transaction']),
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
            models.Index(fields=['account', 'status']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.paypal_order_id} - {self.amount} {self.currency} - {self.status}"

    def is_successful(self):
        """Check if payment was successful"""
        return self.status == 'completed'

    def is_refundable(self):
        """Check if payment can be refunded"""
        return (
            self.status == 'completed' and
            self.amount_refunded < self.amount
        )

    def remaining_refundable_amount(self):
        """Calculate remaining amount that can be refunded"""
        if not self.is_refundable():
            return Decimal('0.00')
        return self.amount - self.amount_refunded


class PayPalSubscription(models.Model):
    """
    Tracks PayPal subscriptions (billing agreements)
    Links to Subscription model for business logic
    """

    STATUS_CHOICES = [
        ('approval_pending', 'Approval Pending'),
        ('approved', 'Approved'),
        ('active', 'Active'),
        ('suspended', 'Suspended'),
        ('cancelled', 'Cancelled'),
        ('expired', 'Expired'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Subscription relationship
    subscription = models.OneToOneField(
        'subscriptions.Subscription',
        on_delete=models.PROTECT,
        related_name='paypal_subscription',
        verbose_name=_('subscription')
    )

    # PayPal fields
    paypal_subscription_id = models.CharField(
        _('PayPal subscription ID'),
        max_length=255,
        unique=True,
        db_index=True,
        help_text='Subscription ID from PayPal'
    )
    paypal_plan_id = models.CharField(
        _('PayPal plan ID'),
        max_length=255,
        help_text='Billing plan ID from PayPal'
    )
    paypal_payer_id = models.CharField(
        _('PayPal payer ID'),
        max_length=255,
        blank=True,
        db_index=True
    )

    # Status
    status = models.CharField(
        _('status'),
        max_length=30,
        choices=STATUS_CHOICES,
        default='approval_pending',
        db_index=True
    )

    # Billing cycle
    start_time = models.DateTimeField(
        _('start time'),
        null=True,
        blank=True
    )
    next_billing_time = models.DateTimeField(
        _('next billing time'),
        null=True,
        blank=True
    )
    last_payment_date = models.DateTimeField(
        _('last payment date'),
        null=True,
        blank=True
    )
    last_payment_amount = models.DecimalField(
        _('last payment amount'),
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )

    # Failed payments
    failed_payment_count = models.IntegerField(
        _('failed payment count'),
        default=0
    )

    # Metadata
    metadata = models.JSONField(_('metadata'), default=dict, blank=True)

    # Timestamps
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)

    class Meta:
        db_table = 'paypal_subscriptions'
        verbose_name = _('PayPal subscription')
        verbose_name_plural = _('PayPal subscriptions')
        indexes = [
            models.Index(fields=['paypal_subscription_id']),
            models.Index(fields=['paypal_plan_id']),
            models.Index(fields=['paypal_payer_id']),
            models.Index(fields=['subscription']),
            models.Index(fields=['status']),
            models.Index(fields=['next_billing_time']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.paypal_subscription_id} - {self.status}"

    def is_active(self):
        """Check if subscription is currently active"""
        return self.status == 'active'

    def days_until_renewal(self):
        """Calculate days until next renewal"""
        if not self.next_billing_time:
            return None
        delta = self.next_billing_time - timezone.now()
        return delta.days


class PayPalWebhookEvent(models.Model):
    """
    Tracks all webhook events received from PayPal
    Ensures idempotent processing and debugging
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # PayPal event details
    paypal_event_id = models.CharField(
        _('PayPal event ID'),
        max_length=255,
        unique=True,
        db_index=True,
        help_text='Event ID from PayPal'
    )
    event_type = models.CharField(
        _('event type'),
        max_length=100,
        db_index=True,
        help_text='Event type (e.g., PAYMENT.CAPTURE.COMPLETED)'
    )
    event_version = models.CharField(
        _('event version'),
        max_length=50,
        blank=True
    )

    # Event data
    data = models.JSONField(
        _('event data'),
        help_text='Full event payload from PayPal'
    )

    # Processing status
    processed = models.BooleanField(
        _('processed'),
        default=False,
        db_index=True
    )
    processed_at = models.DateTimeField(_('processed at'), null=True, blank=True)

    # Error tracking
    error_message = models.TextField(_('error message'), blank=True)
    retry_count = models.IntegerField(_('retry count'), default=0)

    # Verification
    verified = models.BooleanField(
        _('verified'),
        default=False,
        help_text='Whether webhook signature was verified'
    )

    # Timestamps
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    paypal_created_at = models.DateTimeField(
        _('PayPal created at'),
        help_text='When PayPal created this event'
    )

    class Meta:
        db_table = 'paypal_webhook_events'
        verbose_name = _('PayPal webhook event')
        verbose_name_plural = _('PayPal webhook events')
        indexes = [
            models.Index(fields=['paypal_event_id']),
            models.Index(fields=['event_type']),
            models.Index(fields=['processed']),
            models.Index(fields=['created_at']),
            models.Index(fields=['event_type', 'processed']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.event_type} - {self.paypal_event_id}"

    def mark_processed(self):
        """Mark event as successfully processed"""
        self.processed = True
        self.processed_at = timezone.now()
        self.save(update_fields=['processed', 'processed_at'])

    def mark_failed(self, error_message):
        """Mark event as failed with error message"""
        self.error_message = error_message
        self.retry_count += 1
        self.save(update_fields=['error_message', 'retry_count'])


class PayPalPayout(models.Model):
    """
    Tracks PayPal payouts for commission payments
    Links to CommissionPayment model
    """

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
        ('denied', 'Denied'),
        ('returned', 'Returned'),
        ('onhold', 'On Hold'),
        ('blocked', 'Blocked'),
        ('refunded', 'Refunded'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Commission payment relationship
    commission_payment = models.OneToOneField(
        'commissions.CommissionPayment',
        on_delete=models.PROTECT,
        related_name='paypal_payout',
        null=True,
        blank=True,
        verbose_name=_('commission payment')
    )

    # PayPal fields
    paypal_payout_batch_id = models.CharField(
        _('PayPal payout batch ID'),
        max_length=255,
        db_index=True,
        help_text='Payout batch ID from PayPal'
    )
    paypal_payout_item_id = models.CharField(
        _('PayPal payout item ID'),
        max_length=255,
        unique=True,
        db_index=True,
        help_text='Payout item ID from PayPal'
    )

    # Amount
    amount = models.DecimalField(
        _('amount'),
        max_digits=10,
        decimal_places=2
    )
    currency = models.CharField(_('currency'), max_length=3, default='USD')

    # Status
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        db_index=True
    )
    transaction_status = models.CharField(
        _('transaction status'),
        max_length=50,
        blank=True,
        help_text='Detailed transaction status from PayPal'
    )

    # Recipient
    recipient_type = models.CharField(
        _('recipient type'),
        max_length=50,
        default='EMAIL',
        help_text='EMAIL, PHONE, PAYPAL_ID'
    )
    recipient_value = models.CharField(
        _('recipient value'),
        max_length=255,
        help_text='Email, phone number, or PayPal ID'
    )

    # Error tracking
    error_code = models.CharField(_('error code'), max_length=100, blank=True)
    error_message = models.TextField(_('error message'), blank=True)

    # PayPal fees
    paypal_fee = models.DecimalField(
        _('PayPal fee'),
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )

    # Links
    links = models.JSONField(
        _('links'),
        default=dict,
        blank=True,
        help_text='HATEOAS links from PayPal'
    )

    # Metadata
    description = models.TextField(_('description'), blank=True)
    metadata = models.JSONField(_('metadata'), default=dict, blank=True)

    # Timestamps
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)
    processed_at = models.DateTimeField(_('processed at'), null=True, blank=True)

    class Meta:
        db_table = 'paypal_payouts'
        verbose_name = _('PayPal payout')
        verbose_name_plural = _('PayPal payouts')
        indexes = [
            models.Index(fields=['paypal_payout_batch_id']),
            models.Index(fields=['paypal_payout_item_id']),
            models.Index(fields=['commission_payment']),
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.paypal_payout_item_id} - {self.amount} {self.currency} - {self.status}"

    def is_completed(self):
        """Check if payout is completed"""
        return self.status == 'success'
