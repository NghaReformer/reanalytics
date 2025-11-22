#!/bin/bash

# Create Transaction models (CRITICAL - with transaction-based commission rates)
cat > apps/transactions/models.py << 'EOF'
"""
Transaction models for ReAnalytics & Consulting
CRITICAL: Includes transaction-based commission rates
"""

import uuid
from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _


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
            models.Index(fields=['customer']),
            models.Index(fields=['user']),
            models.Index(fields=['status']),
            models.Index(fields=['transaction_number']),
            models.Index(fields=['referred_by_agent']),
            models.Index(fields=['school']),
            models.Index(fields=['region_1']),
            models.Index(fields=['created_at']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.transaction_number} - {self.total_amount} {self.currency}"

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
        Returns list of commission data dictionaries
        """
        if not self.referral_chain:
            return []

        commissions = []

        for referral in self.referral_chain:
            level = referral.get('level')
            agent_id = referral.get('agent_id')

            if not level or not agent_id:
                continue

            # Get rate from transaction (NOT from current config)
            rate_field = f'commission_level_{level}_rate'
            rate = getattr(self, rate_field, None)

            if rate is None or rate == 0:
                continue

            # Calculate commission
            commission_amount = self.total_amount * (Decimal(str(rate)) / Decimal('100'))

            commissions.append({
                'agent_id': agent_id,
                'level': level,
                'rate': rate,
                'base_amount': self.total_amount,
                'commission_amount': commission_amount
            })

        return commissions
EOF

echo "Created Transaction models"
chmod +x /mnt/d/scripts_path/reanalytics/backend/create_critical_models.sh
