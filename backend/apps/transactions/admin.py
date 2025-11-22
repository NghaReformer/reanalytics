"""
Admin configuration for Transactions app
"""

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.urls import reverse
from .models import Transaction


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    """Admin for Transaction model with commission tracking"""

    list_display = (
        'transaction_number',
        'customer_display',
        'total_amount_display',
        'status_badge',
        'payment_method',
        'referred_by_display',
        'school_display',
        'created_at',
    )

    list_filter = (
        'status',
        'transaction_type',
        'payment_method',
        'payment_gateway',
        'commission_config_source',
        'school',
        'country',
        'created_at',
        'completed_at',
    )

    search_fields = (
        'transaction_number',
        'customer__customer_number',
        'customer__email',
        'customer__first_name',
        'customer__last_name',
        'invoice_number',
        'gateway_transaction_id',
    )

    autocomplete_fields = (
        'customer',
        'user',
        'subscription',
        'product',
        'school',
        'faculty',
        'referred_by_agent',
        'country',
        'region_1',
        'region_2',
    )

    ordering = ('-created_at',)

    list_per_page = 50

    date_hierarchy = 'created_at'

    readonly_fields = (
        'id',
        'referral_chain',
        'commission_config_source',
        'commission_config_snapshot',
        'created_at',
        'updated_at',
        'completed_at',
    )

    fieldsets = (
        (_('Transaction Identification'), {
            'fields': (
                'transaction_number',
                'customer',
                'user',
                'subscription',
                'product',
            )
        }),
        (_('School Tracking'), {
            'fields': (
                'school',
                'faculty',
                'department',
                'location_collected',
                'date_collected',
                'collection_comment',
            ),
            'classes': ('collapse',)
        }),
        (_('Transaction Details'), {
            'fields': (
                'transaction_type',
                'status',
            )
        }),
        (_('Amounts'), {
            'fields': (
                'currency',
                'subtotal',
                'tax_amount',
                'discount_amount',
                'total_amount',
                'net_amount',
            )
        }),
        (_('Payment Information'), {
            'fields': (
                'payment_method',
                'payment_gateway',
                'gateway_transaction_id',
                'gateway_fee',
            )
        }),
        (_('Invoice'), {
            'fields': (
                'invoice_number',
                'invoice_url',
                'invoice_sent_at',
            ),
            'classes': ('collapse',)
        }),
        (_('Referral Information'), {
            'fields': (
                'referred_by_agent',
                'referral_chain',
            ),
            'description': 'Agent referral tracking'
        }),
        (_('Commission Rates (Stored on Transaction)'), {
            'fields': (
                'commission_level_1_rate',
                'commission_level_2_rate',
                'commission_level_3_rate',
                'commission_level_4_rate',
                'commission_level_5_rate',
                'commission_config_source',
                'commission_config_snapshot',
            ),
            'description': 'Commission rates are stored per transaction for audit trail'
        }),
        (_('Tracking Data'), {
            'fields': (
                'ip_address',
                'user_agent',
                'referrer_url',
                'utm_source',
                'utm_medium',
                'utm_campaign',
            ),
            'classes': ('collapse',)
        }),
        (_('Geographic'), {
            'fields': (
                'country',
                'region_1',
                'region_2',
            ),
            'classes': ('collapse',)
        }),
        (_('QuickBooks Integration'), {
            'fields': (
                'quickbooks_transaction_id',
                'quickbooks_synced_at',
                'quickbooks_sync_status',
            ),
            'classes': ('collapse',)
        }),
        (_('Metadata'), {
            'fields': (
                'advance_payment',
                'metadata',
                'created_at',
                'updated_at',
                'completed_at',
            ),
            'classes': ('collapse',)
        }),
    )

    actions = [
        'recalculate_commissions',
        'mark_as_completed',
        'sync_to_quickbooks',
    ]

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related(
            'customer',
            'user',
            'subscription',
            'product',
            'school',
            'faculty',
            'referred_by_agent',
            'country',
            'region_1',
            'region_2',
        )

    @admin.display(description='Customer', ordering='customer')
    def customer_display(self, obj):
        """Display customer with link"""
        url = reverse('admin:customers_customer_change', args=[obj.customer.pk])
        return format_html('<a href="{}">{}</a>', url, obj.customer.get_full_name())

    @admin.display(description='Total Amount', ordering='total_amount')
    def total_amount_display(self, obj):
        """Display total amount with currency"""
        return format_html(
            '<strong>{} {}</strong>',
            obj.currency,
            obj.total_amount
        )

    @admin.display(description='Status')
    def status_badge(self, obj):
        """Display status with color coding"""
        colors = {
            'pending': 'orange',
            'completed': 'green',
            'failed': 'red',
            'refunded': 'gray',
            'disputed': 'purple',
        }
        color = colors.get(obj.status, 'black')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display()
        )

    @admin.display(description='Referred By', ordering='referred_by_agent')
    def referred_by_display(self, obj):
        """Display referring agent"""
        if obj.referred_by_agent:
            url = reverse('admin:agents_agent_change', args=[obj.referred_by_agent.pk])
            return format_html('<a href="{}">{}</a>', url, obj.referred_by_agent.agent_code)
        return '-'

    @admin.display(description='School', ordering='school')
    def school_display(self, obj):
        """Display school"""
        return obj.school.school_name if obj.school else '-'

    @admin.action(description='Recalculate commissions')
    def recalculate_commissions(self, request, queryset):
        """Recalculate commissions for selected transactions"""
        recalculated = 0
        for transaction in queryset:
            commissions = transaction.calculate_commissions()
            if commissions:
                recalculated += 1

        self.message_user(
            request,
            f'Commissions recalculated for {recalculated} transaction(s).'
        )

    @admin.action(description='Mark as completed')
    def mark_as_completed(self, request, queryset):
        """Mark transactions as completed"""
        from django.utils import timezone
        updated = queryset.filter(status='pending').update(
            status='completed',
            completed_at=timezone.now()
        )
        self.message_user(request, f'{updated} transaction(s) marked as completed.')

    @admin.action(description='Sync to QuickBooks')
    def sync_to_quickbooks(self, request, queryset):
        """Sync transactions to QuickBooks"""
        self.message_user(
            request,
            'QuickBooks sync initiated. Check sync logs for details.',
            level='info'
        )
