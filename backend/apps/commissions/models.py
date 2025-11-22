import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError
from decimal import Decimal
from django.core.validators import MinValueValidator, MaxValueValidator
from apps.core.validators import validate_percentage, validate_currency_amount, validate_date_range


class CommissionConfigGlobal(models.Model):
    """
    Global commission configuration with SCD Type 2 for historical tracking
    This stores default commission rates that apply to all agents unless overridden
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    level = models.IntegerField(
        _('commission level'),
        help_text='Level in referral chain (1=direct, 2=second level, etc.)'
    )
    commission_value = models.DecimalField(
        _('commission value'),
        max_digits=10,
        decimal_places=4,
        validators=[
            MinValueValidator(Decimal('0.0000'), message='Commission rate cannot be negative'),
            MaxValueValidator(Decimal('100.0000'), message='Commission rate cannot exceed 100%')
        ],
        help_text='Commission rate as percentage (0-100, e.g., 10.0000 = 10%)'
    )
    commission_type = models.CharField(
        _('commission type'),
        max_length=20,
        choices=[
            ('percentage', 'Percentage'),
            ('fixed', 'Fixed Amount')
        ],
        default='percentage'
    )

    # SCD Type 2 fields for historical tracking
    effective_from = models.DateTimeField(_('effective from'))
    effective_to = models.DateTimeField(_('effective to'), null=True, blank=True)
    is_current = models.BooleanField(_('is current'), default=True, db_index=True)

    # Metadata
    notes = models.TextField(_('notes'), blank=True)
    created_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_global_commission_configs'
    )
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)

    class Meta:
        db_table = 'commission_config_global'
        verbose_name = _('global commission configuration')
        verbose_name_plural = _('global commission configurations')
        indexes = [
            models.Index(fields=['level', 'is_current']),
            models.Index(fields=['effective_from', 'effective_to']),
        ]
        ordering = ['level', '-effective_from']

    def __str__(self):
        return f"Level {self.level}: {self.commission_value}% ({'Current' if self.is_current else 'Historical'})"

    def clean(self):
        """Validate commission configuration fields"""
        super().clean()

        # Validate commission value based on type
        if self.commission_value is not None:
            if self.commission_type == 'percentage':
                validate_percentage(self.commission_value, min_value=0, max_value=100, decimal_places=4)
            elif self.commission_type == 'fixed':
                validate_currency_amount(self.commission_value, min_amount=0, max_amount=1000000, decimal_places=2)

        # Validate date range
        if self.effective_from and self.effective_to:
            validate_date_range(self.effective_from, self.effective_to, allow_equal=False)

    def save(self, *args, **kwargs):
        """Override save to ensure validation runs"""
        self.full_clean()
        super().save(*args, **kwargs)


class CommissionConfigAgent(models.Model):
    """
    Agent-specific commission configuration with SCD Type 2
    Overrides global config for specific agents
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    agent = models.ForeignKey(
        'agents.Agent',
        on_delete=models.CASCADE,
        related_name='commission_configs'
    )
    level = models.IntegerField(
        _('commission level'),
        help_text='Level in referral chain (1=direct, 2=second level, etc.)'
    )
    commission_value = models.DecimalField(
        _('commission value'),
        max_digits=10,
        decimal_places=4,
        validators=[
            MinValueValidator(Decimal('0.0000'), message='Commission rate cannot be negative'),
            MaxValueValidator(Decimal('100.0000'), message='Commission rate cannot exceed 100%')
        ],
        help_text='Commission rate as percentage (0-100) or fixed amount'
    )
    commission_type = models.CharField(
        _('commission type'),
        max_length=20,
        choices=[
            ('percentage', 'Percentage'),
            ('fixed', 'Fixed Amount')
        ],
        default='percentage'
    )

    # SCD Type 2 fields
    effective_from = models.DateTimeField(_('effective from'))
    effective_to = models.DateTimeField(_('effective to'), null=True, blank=True)
    is_current = models.BooleanField(_('is current'), default=True, db_index=True)

    # Metadata
    notes = models.TextField(_('notes'), blank=True)
    created_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_agent_commission_configs'
    )
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)

    class Meta:
        db_table = 'commission_config_agent'
        verbose_name = _('agent commission configuration')
        verbose_name_plural = _('agent commission configurations')
        indexes = [
            models.Index(fields=['agent', 'is_current']),
            models.Index(fields=['level']),
            models.Index(fields=['effective_from', 'effective_to']),
        ]
        ordering = ['agent', 'level', '-effective_from']

    def __str__(self):
        return f"{self.agent.agent_code} - Level {self.level}: {self.commission_value}% ({'Current' if self.is_current else 'Historical'})"

    def clean(self):
        """Validate agent commission configuration fields"""
        super().clean()

        # Validate commission value based on type
        if self.commission_value is not None:
            if self.commission_type == 'percentage':
                validate_percentage(self.commission_value, min_value=0, max_value=100, decimal_places=4)
            elif self.commission_type == 'fixed':
                validate_currency_amount(self.commission_value, min_amount=0, max_amount=1000000, decimal_places=2)

        # Validate date range
        if self.effective_from and self.effective_to:
            validate_date_range(self.effective_from, self.effective_to, allow_equal=False)

    def save(self, *args, **kwargs):
        """Override save to ensure validation runs"""
        self.full_clean()
        super().save(*args, **kwargs)


class Commission(models.Model):
    """
    Individual commission record created when a transaction generates commissions
    Links to transaction and agent who earned the commission
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Transaction that generated this commission
    transaction = models.ForeignKey(
        'transactions.Transaction',
        on_delete=models.PROTECT,
        related_name='commissions'
    )

    # Agent who earned this commission
    agent = models.ForeignKey(
        'agents.Agent',
        on_delete=models.PROTECT,
        related_name='earned_commissions'
    )

    # Commission details
    level = models.IntegerField(
        _('referral level'),
        help_text='Level in referral chain (1=direct, 2=second, etc.)'
    )
    commission_rate = models.DecimalField(
        _('commission rate'),
        max_digits=10,
        decimal_places=4,
        help_text='Rate used for calculation (stored from transaction)'
    )
    commission_amount = models.DecimalField(
        _('commission amount'),
        max_digits=10,
        decimal_places=2
    )
    currency = models.CharField(_('currency'), max_length=3, default='USD')

    # Status tracking
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('approved', 'Approved'),
            ('paid', 'Paid'),
            ('cancelled', 'Cancelled'),
            ('on_hold', 'On Hold'),
        ],
        default='pending',
        db_index=True
    )

    # Payment tracking
    payment = models.ForeignKey(
        'CommissionPayment',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='commissions'
    )
    paid_at = models.DateTimeField(_('paid at'), null=True, blank=True)

    # Approval workflow
    approved_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_commissions'
    )
    approved_at = models.DateTimeField(_('approved at'), null=True, blank=True)

    # Notes and metadata
    notes = models.TextField(_('notes'), blank=True)
    metadata = models.JSONField(_('metadata'), default=dict, blank=True)

    # Timestamps
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)

    class Meta:
        db_table = 'commissions'
        verbose_name = _('commission')
        verbose_name_plural = _('commissions')
        indexes = [
            # Foreign key indexes
            models.Index(fields=['transaction']),
            models.Index(fields=['agent']),
            models.Index(fields=['payment']),
            models.Index(fields=['approved_by']),
            # Query filter indexes
            models.Index(fields=['status']),
            models.Index(fields=['level']),
            models.Index(fields=['currency']),
            # Timestamp indexes
            models.Index(fields=['created_at']),
            models.Index(fields=['paid_at']),
            models.Index(fields=['approved_at']),
            # Composite indexes for common queries (CRITICAL FOR PERFORMANCE)
            models.Index(fields=['agent', 'status', 'created_at'], name='comm_agent_status_created_idx'),
            models.Index(fields=['transaction', 'level'], name='comm_txn_level_idx'),
            models.Index(fields=['status', 'created_at'], name='comm_status_created_idx'),
            models.Index(fields=['agent', 'status', 'paid_at'], name='comm_agent_status_paid_idx'),
            models.Index(fields=['status', 'payment'], name='comm_status_payment_idx'),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.agent.agent_code} - Level {self.level}: {self.commission_amount} {self.currency}"

    def clean(self):
        """Validate commission fields"""
        super().clean()

        # Validate commission rate (percentage)
        if self.commission_rate is not None:
            validate_percentage(self.commission_rate, min_value=0, max_value=100, decimal_places=4)

        # Validate commission amount (currency)
        if self.commission_amount is not None:
            validate_currency_amount(self.commission_amount, min_amount=0, max_amount=1000000, decimal_places=2)

        # Validate commission doesn't exceed transaction amount
        if self.transaction and self.commission_amount:
            from apps.core.validators import validate_commission_amount_vs_transaction
            validate_commission_amount_vs_transaction(self.commission_amount, self.transaction.total_amount)

    def save(self, *args, **kwargs):
        """Override save to ensure validation runs"""
        self.full_clean()
        super().save(*args, **kwargs)

    def approve(self, user):
        """
        Approve this commission.

        DEPRECATED: Use services.approve_commission() instead for proper
        transaction handling and race condition protection.

        This method is kept for backward compatibility but logs a warning.
        """
        import logging
        logger = logging.getLogger(__name__)
        logger.warning(
            f"DEPRECATED: Direct call to Commission.approve() for {self.id}. "
            f"Use services.approve_commission() instead."
        )

        self.status = 'approved'
        self.approved_by = user
        from django.utils import timezone
        self.approved_at = timezone.now()
        self.save()

    def mark_paid(self, payment):
        """
        Mark this commission as paid.

        DEPRECATED: Use services.complete_commission_payment() instead for proper
        transaction handling and race condition protection.

        This method is kept for backward compatibility but logs a warning.
        """
        import logging
        logger = logging.getLogger(__name__)
        logger.warning(
            f"DEPRECATED: Direct call to Commission.mark_paid() for {self.id}. "
            f"Use services.complete_commission_payment() instead."
        )

        self.status = 'paid'
        self.payment = payment
        from django.utils import timezone
        self.paid_at = timezone.now()
        self.save()


class CommissionPayment(models.Model):
    """
    Batch payment to an agent for multiple commissions
    Tracks actual money transfers to agents
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Agent receiving payment
    agent = models.ForeignKey(
        'agents.Agent',
        on_delete=models.PROTECT,
        related_name='commission_payments'
    )

    # Payment details
    payment_number = models.CharField(_('payment number'), max_length=50, unique=True)
    total_amount = models.DecimalField(_('total amount'), max_digits=10, decimal_places=2)
    currency = models.CharField(_('currency'), max_length=3, default='USD')

    # Payment method
    payment_method = models.CharField(
        _('payment method'),
        max_length=50,
        choices=[
            ('bank_transfer', 'Bank Transfer'),
            ('paypal', 'PayPal'),
            ('stripe', 'Stripe'),
            ('check', 'Check'),
            ('cash', 'Cash'),
            ('other', 'Other'),
        ]
    )
    payment_gateway = models.CharField(_('payment gateway'), max_length=50, blank=True)
    gateway_transaction_id = models.CharField(_('gateway transaction ID'), max_length=255, blank=True)

    # Bank account details (encrypted in production)
    bank_account_number = models.CharField(_('bank account number'), max_length=100, blank=True)
    bank_name = models.CharField(_('bank name'), max_length=100, blank=True)
    bank_code = models.CharField(_('bank code'), max_length=50, blank=True)

    # Status
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('processing', 'Processing'),
            ('completed', 'Completed'),
            ('failed', 'Failed'),
            ('cancelled', 'Cancelled'),
        ],
        default='pending',
        db_index=True
    )

    # Processing tracking
    processed_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='processed_commission_payments'
    )
    processed_at = models.DateTimeField(_('processed at'), null=True, blank=True)
    completed_at = models.DateTimeField(_('completed at'), null=True, blank=True)

    # Notes and metadata
    notes = models.TextField(_('notes'), blank=True)
    metadata = models.JSONField(_('metadata'), default=dict, blank=True)

    # Timestamps
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)

    class Meta:
        db_table = 'commission_payments'
        verbose_name = _('commission payment')
        verbose_name_plural = _('commission payments')
        indexes = [
            models.Index(fields=['agent']),
            models.Index(fields=['status']),
            models.Index(fields=['payment_number']),
            models.Index(fields=['created_at']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"Payment {self.payment_number} to {self.agent.agent_code}: {self.total_amount} {self.currency}"

    def clean(self):
        """Validate commission payment fields"""
        super().clean()

        # Validate total amount
        if self.total_amount is not None:
            validate_currency_amount(self.total_amount, min_amount=0, max_amount=10000000, decimal_places=2)

    def save(self, *args, **kwargs):
        """Override save to ensure validation runs"""
        self.full_clean()
        super().save(*args, **kwargs)

    def get_total_commissions(self):
        """Calculate total amount from associated commissions"""
        from django.db.models import Sum
        total = self.commissions.aggregate(total=Sum('commission_amount'))['total']
        return total or Decimal('0.00')

    def mark_completed(self, user):
        """Mark payment as completed"""
        self.status = 'completed'
        self.processed_by = user
        from django.utils import timezone
        self.completed_at = timezone.now()
        self.save()

        # Mark all associated commissions as paid
        for commission in self.commissions.all():
            commission.mark_paid(self)
