"""
Admin configuration for Commissions app
"""

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.urls import reverse
from django.db.models import Sum, Count
from .models import (
    Commission,
    CommissionPayment,
    CommissionConfigGlobal,
    CommissionConfigAgent
)


@admin.register(Commission)
class CommissionAdmin(admin.ModelAdmin):
    """Admin for Commission model"""

    list_display = (
        'agent_display',
        'transaction_display',
        'level',
        'commission_rate',
        'commission_amount_display',
        'status_badge',
        'payment_display',
        'created_at',
    )

    list_filter = (
        'status',
        'level',
        'currency',
        'created_at',
        'paid_at',
        'approved_at',
    )

    search_fields = (
        'agent__agent_code',
        'agent__email',
        'transaction__transaction_number',
    )

    autocomplete_fields = (
        'transaction',
        'agent',
        'payment',
        'approved_by',
    )

    ordering = ('-created_at',)

    list_per_page = 50

    date_hierarchy = 'created_at'

    readonly_fields = (
        'id',
        'transaction',
        'agent',
        'level',
        'commission_rate',
        'commission_amount',
        'currency',
        'created_at',
        'updated_at',
        'paid_at',
        'approved_at',
    )

    fieldsets = (
        (_('Commission Details'), {
            'fields': (
                'transaction',
                'agent',
                'level',
                'commission_rate',
                'commission_amount',
                'currency',
            )
        }),
        (_('Status & Payment'), {
            'fields': (
                'status',
                'payment',
                'paid_at',
            )
        }),
        (_('Approval'), {
            'fields': (
                'approved_by',
                'approved_at',
            )
        }),
        (_('Notes & Metadata'), {
            'fields': (
                'notes',
                'metadata',
            ),
            'classes': ('collapse',)
        }),
        (_('Timestamps'), {
            'fields': (
                'created_at',
                'updated_at',
            )
        }),
    )

    actions = [
        'approve_commissions',
        'mark_as_paid',
        'put_on_hold',
    ]

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related(
            'transaction',
            'agent',
            'payment',
            'approved_by',
        )

    @admin.display(description='Agent', ordering='agent')
    def agent_display(self, obj):
        """Display agent"""
        url = reverse('admin:agents_agent_change', args=[obj.agent.pk])
        return format_html('<a href="{}">{}</a>', url, obj.agent.agent_code)

    @admin.display(description='Transaction', ordering='transaction')
    def transaction_display(self, obj):
        """Display transaction"""
        url = reverse('admin:transactions_transaction_change', args=[obj.transaction.pk])
        return format_html('<a href="{}">{}</a>', url, obj.transaction.transaction_number)

    @admin.display(description='Amount', ordering='commission_amount')
    def commission_amount_display(self, obj):
        """Display commission amount"""
        return format_html(
            '<strong>{} {}</strong>',
            obj.currency,
            obj.commission_amount
        )

    @admin.display(description='Status')
    def status_badge(self, obj):
        """Display status with color coding"""
        colors = {
            'pending': 'orange',
            'approved': 'blue',
            'paid': 'green',
            'cancelled': 'red',
            'on_hold': 'gray',
        }
        color = colors.get(obj.status, 'black')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display()
        )

    @admin.display(description='Payment', ordering='payment')
    def payment_display(self, obj):
        """Display payment"""
        if obj.payment:
            url = reverse('admin:commissions_commissionpayment_change', args=[obj.payment.pk])
            return format_html('<a href="{}">{}</a>', url, obj.payment.payment_number)
        return '-'

    @admin.action(description='Approve selected commissions')
    def approve_commissions(self, request, queryset):
        """Approve commissions"""
        updated = 0
        for commission in queryset.filter(status='pending'):
            commission.approve(request.user)
            updated += 1

        self.message_user(request, f'{updated} commission(s) approved.')

    @admin.action(description='Mark as paid')
    def mark_as_paid(self, request, queryset):
        """Mark commissions as paid (creates payment)"""
        self.message_user(
            request,
            'Use Commission Payments admin to create batch payments.',
            level='info'
        )

    @admin.action(description='Put on hold')
    def put_on_hold(self, request, queryset):
        """Put commissions on hold"""
        updated = queryset.update(status='on_hold')
        self.message_user(request, f'{updated} commission(s) put on hold.')


@admin.register(CommissionPayment)
class CommissionPaymentAdmin(admin.ModelAdmin):
    """Admin for CommissionPayment model"""

    list_display = (
        'payment_number',
        'agent_display',
        'total_amount_display',
        'status_badge',
        'payment_method',
        'commission_count',
        'created_at',
    )

    list_filter = (
        'status',
        'payment_method',
        'payment_gateway',
        'created_at',
        'processed_at',
        'completed_at',
    )

    search_fields = (
        'payment_number',
        'agent__agent_code',
        'agent__email',
        'gateway_transaction_id',
        'bank_account_number',
    )

    autocomplete_fields = (
        'agent',
        'processed_by',
    )

    ordering = ('-created_at',)

    list_per_page = 50

    date_hierarchy = 'created_at'

    readonly_fields = (
        'id',
        'created_at',
        'updated_at',
        'processed_at',
        'completed_at',
        'commission_total',
    )

    fieldsets = (
        (_('Payment Details'), {
            'fields': (
                'payment_number',
                'agent',
                'total_amount',
                'currency',
            )
        }),
        (_('Payment Method'), {
            'fields': (
                'payment_method',
                'payment_gateway',
                'gateway_transaction_id',
            )
        }),
        (_('Bank Details'), {
            'fields': (
                'bank_account_number',
                'bank_name',
                'bank_code',
            ),
            'classes': ('collapse',)
        }),
        (_('Status & Processing'), {
            'fields': (
                'status',
                'processed_by',
                'processed_at',
                'completed_at',
            )
        }),
        (_('Notes & Metadata'), {
            'fields': (
                'notes',
                'metadata',
            ),
            'classes': ('collapse',)
        }),
        (_('Timestamps'), {
            'fields': (
                'created_at',
                'updated_at',
                'commission_total',
            )
        }),
    )

    actions = [
        'mark_as_processing',
        'mark_as_completed',
        'mark_as_failed',
    ]

    def get_queryset(self, request):
        """Optimize queryset with aggregates"""
        qs = super().get_queryset(request)
        return qs.select_related('agent', 'processed_by').annotate(
            total_commissions=Count('commissions'),
            sum_commissions=Sum('commissions__commission_amount')
        )

    @admin.display(description='Agent', ordering='agent')
    def agent_display(self, obj):
        """Display agent"""
        url = reverse('admin:agents_agent_change', args=[obj.agent.pk])
        return format_html('<a href="{}">{}</a>', url, obj.agent.agent_code)

    @admin.display(description='Total Amount', ordering='total_amount')
    def total_amount_display(self, obj):
        """Display total amount"""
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
            'processing': 'blue',
            'completed': 'green',
            'failed': 'red',
            'cancelled': 'gray',
        }
        color = colors.get(obj.status, 'black')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display()
        )

    @admin.display(description='Commissions')
    def commission_count(self, obj):
        """Display commission count"""
        count = obj.total_commissions if hasattr(obj, 'total_commissions') else obj.commissions.count()
        return format_html(
            '<a href="{}?payment__id__exact={}">{} commissions</a>',
            reverse('admin:commissions_commission_changelist'),
            obj.id,
            count
        )

    @admin.display(description='Commission Total')
    def commission_total(self, obj):
        """Display total from commissions"""
        total = obj.get_total_commissions()
        return f'{obj.currency} {total}'

    @admin.action(description='Mark as processing')
    def mark_as_processing(self, request, queryset):
        """Mark payments as processing"""
        updated = queryset.filter(status='pending').update(status='processing')
        self.message_user(request, f'{updated} payment(s) marked as processing.')

    @admin.action(description='Mark as completed')
    def mark_as_completed(self, request, queryset):
        """Mark payments as completed"""
        updated = 0
        for payment in queryset.filter(status__in=['pending', 'processing']):
            payment.mark_completed(request.user)
            updated += 1

        self.message_user(request, f'{updated} payment(s) marked as completed.')

    @admin.action(description='Mark as failed')
    def mark_as_failed(self, request, queryset):
        """Mark payments as failed"""
        updated = queryset.update(status='failed')
        self.message_user(request, f'{updated} payment(s) marked as failed.')


@admin.register(CommissionConfigGlobal)
class CommissionConfigGlobalAdmin(admin.ModelAdmin):
    """Admin for CommissionConfigGlobal model"""

    list_display = (
        'level',
        'commission_value_display',
        'commission_type',
        'is_current',
        'effective_from',
        'effective_to',
    )

    list_filter = (
        'is_current',
        'commission_type',
        'level',
        'effective_from',
    )

    search_fields = ('notes',)

    autocomplete_fields = ('created_by',)

    ordering = ('-is_current', 'level', '-effective_from')

    list_per_page = 50

    readonly_fields = (
        'id',
        'created_at',
        'updated_at',
    )

    fieldsets = (
        (_('Commission Configuration'), {
            'fields': (
                'level',
                'commission_value',
                'commission_type',
            )
        }),
        (_('SCD Type 2 Tracking'), {
            'fields': (
                'effective_from',
                'effective_to',
                'is_current',
            ),
            'description': 'Slowly Changing Dimension tracking for historical rates'
        }),
        (_('Metadata'), {
            'fields': (
                'notes',
                'created_by',
                'created_at',
                'updated_at',
            )
        }),
    )

    @admin.display(description='Commission Value', ordering='commission_value')
    def commission_value_display(self, obj):
        """Display commission value"""
        if obj.commission_type == 'percentage':
            return format_html('<strong>{}%</strong>', obj.commission_value)
        return format_html('<strong>${}</strong>', obj.commission_value)


@admin.register(CommissionConfigAgent)
class CommissionConfigAgentAdmin(admin.ModelAdmin):
    """Admin for CommissionConfigAgent model"""

    list_display = (
        'agent_display',
        'level',
        'commission_value_display',
        'commission_type',
        'is_current',
        'effective_from',
        'effective_to',
    )

    list_filter = (
        'is_current',
        'commission_type',
        'level',
        'effective_from',
    )

    search_fields = (
        'agent__agent_code',
        'agent__email',
        'notes',
    )

    autocomplete_fields = ('agent', 'created_by')

    ordering = ('-is_current', 'agent', 'level', '-effective_from')

    list_per_page = 50

    readonly_fields = (
        'id',
        'created_at',
        'updated_at',
    )

    fieldsets = (
        (_('Agent Configuration'), {
            'fields': (
                'agent',
                'level',
                'commission_value',
                'commission_type',
            )
        }),
        (_('SCD Type 2 Tracking'), {
            'fields': (
                'effective_from',
                'effective_to',
                'is_current',
            ),
            'description': 'Slowly Changing Dimension tracking for historical rates'
        }),
        (_('Metadata'), {
            'fields': (
                'notes',
                'created_by',
                'created_at',
                'updated_at',
            )
        }),
    )

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related('agent', 'created_by')

    @admin.display(description='Agent', ordering='agent')
    def agent_display(self, obj):
        """Display agent"""
        url = reverse('admin:agents_agent_change', args=[obj.agent.pk])
        return format_html('<a href="{}">{}</a>', url, obj.agent.agent_code)

    @admin.display(description='Commission Value', ordering='commission_value')
    def commission_value_display(self, obj):
        """Display commission value"""
        if obj.commission_type == 'percentage':
            return format_html('<strong>{}%</strong>', obj.commission_value)
        return format_html('<strong>${}</strong>', obj.commission_value)
