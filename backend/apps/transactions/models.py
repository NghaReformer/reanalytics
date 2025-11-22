"""
Transaction models for ReAnalytics & Consulting
CRITICAL: Includes transaction-based commission rates
"""

import uuid
from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError
from apps.core.validators import (
    validate_currency_amount,
    validate_percentage,
    validate_commission_rates_total
)


class Transaction(models.Model):
    """
    Transactions table - CRITICAL MODEL
    Commission rates are STORED on each transaction and used for calculations
    """

    TRANSACTION_TYPE_CHOICES = [
        ('subscription_charge', 'Subscription Charge'),
        ('one_time_purchase', 'One-Time Purchase'),
        ('refund', 'Refund'),
        ('chargeback', 'Chargeback'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
        ('disputed', 'Disputed'),
    ]

    COMMISSION_SOURCE_CHOICES = [
        ('agent_config', 'Agent Configuration'),
        ('global_config', 'Global Configuration'),
        ('manual_override', 'Manual Override'),
        ('system_default', 'System Default'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    transaction_number = models.CharField(_('transaction number'), max_length=50, unique=True)

    # Core relationships
    customer = models.ForeignKey(
        'customers.Customer',
        on_delete=models.PROTECT,
        related_name='transactions'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='transactions'
    )
    subscription = models.ForeignKey(
        'subscriptions.Subscription',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='transactions'
    )
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='transactions'
    )

    # School tracking
    school = models.ForeignKey(
        'schools.School',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='transactions'
    )
    faculty = models.ForeignKey(
        'schools.SchoolFaculty',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='transactions'
    )
    department = models.CharField(_('department'), max_length=255, blank=True)
    location_collected = models.CharField(_('location collected'), max_length=255, blank=True)
    date_collected = models.DateTimeField(_('date collected'), null=True, blank=True)
    collection_comment = models.TextField(_('collection comment'), blank=True)

    # Transaction details
    transaction_type = models.CharField(_('transaction type'), max_length=50, choices=TRANSACTION_TYPE_CHOICES)
    status = models.CharField(_('status'), max_length=20, choices=STATUS_CHOICES)

    # Amounts
    currency = models.CharField(_('currency'), max_length=3, default='USD')
    subtotal = models.DecimalField(_('subtotal'), max_digits=10, decimal_places=2)
    tax_amount = models.DecimalField(_('tax amount'), max_digits=10, decimal_places=2, default=0)
    discount_amount = models.DecimalField(_('discount amount'), max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(_('total amount'), max_digits=10, decimal_places=2)
    net_amount = models.DecimalField(_('net amount'), max_digits=10, decimal_places=2)

    # Payment information
    payment_method = models.CharField(_('payment method'), max_length=50, blank=True)
    payment_gateway = models.CharField(_('payment gateway'), max_length=50, blank=True)
    gateway_transaction_id = models.CharField(_('gateway transaction ID'), max_length=255, blank=True)
    gateway_fee = models.DecimalField(_('gateway fee'), max_digits=10, decimal_places=2, null=True, blank=True)

    # Invoice
    invoice_number = models.CharField(_('invoice number'), max_length=50, blank=True)
    invoice_url = models.URLField(_('invoice URL'), max_length=500, blank=True)
    invoice_sent_at = models.DateTimeField(_('invoice sent at'), null=True, blank=True)

    # Referral information
    referred_by_agent = models.ForeignKey(
        'agents.Agent',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='transactions'
    )
    referral_chain = models.JSONField(_('referral chain'), default=list, blank=True)

    # CRITICAL: TRANSACTION-BASED COMMISSION RATES
    # These rates are populated when transaction is created and used for ALL commission calculations
    commission_level_1_rate = models.DecimalField(
        _('commission level 1 rate'),
        max_digits=10,
        decimal_places=4,
        default=10.0000,
        help_text='Commission rate for level 1 (e.g., 10.0000 = 10%)'
    )
    commission_level_2_rate = models.DecimalField(
        _('commission level 2 rate'),
        max_digits=10,
        decimal_places=4,
        default=5.0000,
        help_text='Commission rate for level 2'
    )
    commission_level_3_rate = models.DecimalField(
        _('commission level 3 rate'),
        max_digits=10,
        decimal_places=4,
        default=2.0000,
        help_text='Commission rate for level 3'
    )
    commission_level_4_rate = models.DecimalField(
        _('commission level 4 rate'),
        max_digits=10,
        decimal_places=4,
        null=True,
        blank=True
    )
    commission_level_5_rate = models.DecimalField(
        _('commission level 5 rate'),
        max_digits=10,
        decimal_places=4,
        null=True,
        blank=True
    )

    commission_config_source = models.CharField(
        _('commission config source'),
        max_length=50,
        choices=COMMISSION_SOURCE_CHOICES,
        blank=True
    )
    commission_config_snapshot = models.JSONField(
        _('commission config snapshot'),
        default=dict,
        blank=True,
        help_text='Full snapshot of configuration used'
    )

    # Tracking
    ip_address = models.GenericIPAddressField(_('IP address'), null=True, blank=True)
    user_agent = models.TextField(_('user agent'), blank=True)
    referrer_url = models.TextField(_('referrer URL'), blank=True)
    utm_source = models.CharField(_('UTM source'), max_length=100, blank=True)
    utm_medium = models.CharField(_('UTM medium'), max_length=100, blank=True)
    utm_campaign = models.CharField(_('UTM campaign'), max_length=100, blank=True)

    # Geographic
    country = models.ForeignKey(
        'geography.Country',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='transactions'
    )
    region_1 = models.ForeignKey(
        'geography.Region',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='transactions_region_1'
    )
    region_2 = models.ForeignKey(
        'geography.Region',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='transactions_region_2'
    )

    # QuickBooks integration
    quickbooks_transaction_id = models.CharField(_('QuickBooks transaction ID'), max_length=100, blank=True)
    quickbooks_synced_at = models.DateTimeField(_('QuickBooks synced at'), null=True, blank=True)
    quickbooks_sync_status = models.CharField(_('QuickBooks sync status'), max_length=20, blank=True)

    # Advanced payment tracking
    advance_payment = models.DecimalField(_('advance payment'), max_digits=10, decimal_places=2, default=0)

    # Metadata
    metadata = models.JSONField(_('metadata'), default=dict, blank=True)
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)
    completed_at = models.DateTimeField(_('completed at'), null=True, blank=True)

    class Meta:
        db_table = 'transactions'
        verbose_name = _('transaction')
        verbose_name_plural = _('transactions')
        indexes = [
            # Foreign key indexes for JOIN optimization
            models.Index(fields=['customer']),
            models.Index(fields=['user']),
            models.Index(fields=['subscription']),
            models.Index(fields=['product']),
            models.Index(fields=['referred_by_agent']),
            models.Index(fields=['school']),
            models.Index(fields=['faculty']),
            models.Index(fields=['country']),
            models.Index(fields=['region_1']),
            models.Index(fields=['region_2']),
            # Query filter indexes
            models.Index(fields=['status']),
            models.Index(fields=['transaction_type']),
            models.Index(fields=['transaction_number']),
            models.Index(fields=['payment_method']),
            models.Index(fields=['payment_gateway']),
            # Timestamp indexes for sorting/filtering
            models.Index(fields=['created_at']),
            models.Index(fields=['completed_at']),
            # Composite indexes for common queries (CRITICAL FOR PERFORMANCE)
            models.Index(fields=['status', 'created_at'], name='txn_status_created_idx'),
            models.Index(fields=['customer', 'status'], name='txn_customer_status_idx'),
            models.Index(fields=['referred_by_agent', 'status', 'created_at'], name='txn_agent_status_created_idx'),
            models.Index(fields=['status', 'payment_method'], name='txn_status_payment_idx'),
            models.Index(fields=['created_at', 'status', 'customer'], name='txn_date_status_cust_idx'),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.transaction_number} - {self.total_amount} {self.currency}"

    def clean(self):
        """
        Validate model fields including referral_chain structure and financial amounts
        SECURITY: Prevents SQL injection and malformed data
        """
        super().clean()

        # Validate financial amounts
        if self.subtotal is not None:
            validate_currency_amount(self.subtotal, min_amount=0, max_amount=1000000, decimal_places=2)

        if self.total_amount is not None:
            validate_currency_amount(self.total_amount, min_amount=0, max_amount=1000000, decimal_places=2)

        if self.net_amount is not None:
            validate_currency_amount(self.net_amount, min_amount=0, max_amount=1000000, decimal_places=2)

        if self.tax_amount is not None and self.tax_amount < 0:
            raise ValidationError({'tax_amount': 'Tax amount cannot be negative'})

        if self.discount_amount is not None and self.discount_amount < 0:
            raise ValidationError({'discount_amount': 'Discount amount cannot be negative'})

        if self.gateway_fee is not None and self.gateway_fee < 0:
            raise ValidationError({'gateway_fee': 'Gateway fee cannot be negative'})

        # Validate commission rates
        commission_rates = {}
        for level in range(1, 6):
            rate_field = f'commission_level_{level}_rate'
            rate_value = getattr(self, rate_field, None)
            if rate_value is not None:
                validate_percentage(rate_value, min_value=0, max_value=100, decimal_places=4)
                commission_rates[level] = rate_value

        # Validate total commission rates don't exceed 100%
        if commission_rates:
            validate_commission_rates_total(commission_rates, max_total=100)

        # Validate discount doesn't exceed subtotal
        if self.subtotal and self.discount_amount and self.discount_amount > self.subtotal:
            raise ValidationError({
                'discount_amount': f'Discount amount ({self.discount_amount}) cannot exceed subtotal ({self.subtotal})'
            })

        # Validate total calculation
        if self.subtotal is not None and self.tax_amount is not None and self.discount_amount is not None and self.total_amount is not None:
            expected_total = self.subtotal + self.tax_amount - self.discount_amount
            if abs(self.total_amount - expected_total) > Decimal('0.01'):
                raise ValidationError({
                    'total_amount': f'Total amount ({self.total_amount}) should equal subtotal + tax - discount ({expected_total})'
                })

        # Validate referral_chain structure
        if self.referral_chain:
            if not isinstance(self.referral_chain, list):
                raise ValidationError({'referral_chain': 'Must be a list'})

            for idx, item in enumerate(self.referral_chain):
                if not isinstance(item, dict):
                    raise ValidationError({
                        'referral_chain': f'Item {idx} must be a dictionary'
                    })

                required_keys = {'agent_id', 'level'}
                if not required_keys.issubset(item.keys()):
                    raise ValidationError({
                        'referral_chain': f'Item {idx} must contain keys: {required_keys}'
                    })

                # Validate UUID format for agent_id
                try:
                    uuid.UUID(str(item['agent_id']))
                except (ValueError, AttributeError, TypeError):
                    raise ValidationError({
                        'referral_chain': f'Item {idx} agent_id must be a valid UUID'
                    })

                # Validate level is positive integer
                try:
                    level = int(item['level'])
                    if level < 1:
                        raise ValueError
                except (ValueError, TypeError):
                    raise ValidationError({
                        'referral_chain': f'Item {idx} level must be a positive integer'
                    })

    def save(self, *args, **kwargs):
        """Override save to ensure validation runs"""
        self.full_clean()
        super().save(*args, **kwargs)

    def populate_commission_rates(self):
        """
        Populate commission rates from agent config or global config
        Called when transaction is created
        """
        from apps.commissions.models import CommissionConfigAgent, CommissionConfigGlobal

        if not self.referred_by_agent:
            return

        # Try agent-specific rates first
        agent_configs = CommissionConfigAgent.objects.filter(
            agent=self.referred_by_agent,
            is_current=True
        ).order_by('level')

        if agent_configs.exists():
            # Use agent-specific rates
            for config in agent_configs:
                setattr(self, f'commission_level_{config.level}_rate', config.commission_value)
            self.commission_config_source = 'agent_config'
            self.commission_config_snapshot = {
                'source': 'agent',
                'agent_id': str(self.referred_by_agent.id),
                'configs': [
                    {
                        'level': c.level,
                        'rate': float(c.commission_value),
                        'type': c.commission_type
                    } for c in agent_configs
                ]
            }
        else:
            # Use global rates
            global_configs = CommissionConfigGlobal.objects.filter(
                is_current=True
            ).order_by('level')

            for config in global_configs:
                setattr(self, f'commission_level_{config.level}_rate', config.commission_value)
            self.commission_config_source = 'global_config'
            self.commission_config_snapshot = {
                'source': 'global',
                'configs': [
                    {
                        'level': c.level,
                        'rate': float(c.commission_value),
                        'type': c.commission_type
                    } for c in global_configs
                ]
            }

    def calculate_commissions(self):
        """
        Calculate commissions using rates stored on this transaction
        SECURITY: Uses database locking to prevent duplicate commission creation
        Returns list of commission data dictionaries
        """
        from django.db import transaction as db_transaction

        with db_transaction.atomic():
            # Lock the transaction row to prevent concurrent calculations
            txn = Transaction.objects.select_for_update().get(pk=self.pk)

            # Check if commissions already exist
            from apps.commissions.models import Commission
            if Commission.objects.filter(transaction=txn).exists():
                return []  # Already calculated, return empty list

            if not txn.referral_chain:
                return []

            commissions = []

            for referral in txn.referral_chain:
                level = referral.get('level')
                agent_id = referral.get('agent_id')

                if not level or not agent_id:
                    continue

                # Get rate from transaction (NOT from current config)
                rate_field = f'commission_level_{level}_rate'
                rate = getattr(txn, rate_field, None)

                if rate is None or rate == 0:
                    continue

                # Calculate commission
                commission_amount = txn.total_amount * (Decimal(str(rate)) / Decimal('100'))

                commissions.append({
                    'agent_id': agent_id,
                    'level': level,
                    'rate': rate,
                    'base_amount': txn.total_amount,
                    'commission_amount': commission_amount
                })

            return commissions
