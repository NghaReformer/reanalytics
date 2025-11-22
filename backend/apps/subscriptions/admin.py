"""
Admin configuration for Subscriptions app
Enhanced with badges, statistics, and bulk actions
"""

import json
from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from django.db.models import Sum
from .models import Subscription, SubscriptionEvent


class SubscriptionEventInline(admin.TabularInline):
    """Inline admin for subscription events"""
    model = SubscriptionEvent
    extra = 0
    fields = ('event_type', 'description', 'created_at', 'created_by')
    readonly_fields = ('event_type', 'description', 'created_at', 'created_by')
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    """Enhanced Admin for Subscription model with badges and statistics"""

    inlines = [SubscriptionEventInline]

    list_display = (
        'subscription_number',
        'customer_link',
        'product_link',
        'status_badge',
        'billing_period',
        'amount_display',
        'next_billing_date',
        'failed_payments_badge',
        'auto_renewal_badge',
        'created_at',
    )

    list_filter = (
        'status',
        'billing_period',
        'auto_renewal_enabled',
        'is_trial_active',
        'cancel_at_period_end',
        'created_at',
        'start_date',
        'next_billing_date',
    )

    search_fields = (
        'subscription_number',
        'customer__customer_number',
        'customer__email',
        'customer__first_name',
        'customer__last_name',
        'product__name',
        'gateway_subscription_id',
    )

    autocomplete_fields = (
        'customer',
        'user',
        'product',
        'product_price',
        'referred_by_agent',
        'cancelled_by',
        'created_by',
        'updated_by',
    )

    ordering = ('-created_at',)

    list_per_page = 50

    date_hierarchy = 'created_at'

    readonly_fields = (
        'id',
        'subscription_number',
        'renewal_count',
        'total_paid',
        'outstanding_balance',
        'failed_payment_count',
        'last_failed_payment_date',
        'created_at',
        'updated_at',
        'cancelled_at',
        'usage_stats_display',
        'payment_health_display',
        'lifecycle_display',
    )

    fieldsets = (
        (_('Subscription Details'), {
            'fields': (
                'id',
                'subscription_number',
                'customer',
                'user',
                'product',
                'product_price',
            )
        }),
        (_('Status & Billing'), {
            'fields': (
                'status',
                'billing_period',
                'billing_interval_days',
                'currency',
                'amount',
                'setup_fee',
            )
        }),
        (_('Dates'), {
            'fields': (
                'start_date',
                'end_date',
                'next_billing_date',
                'last_billing_date',
                'current_period_start',
                'current_period_end',
            )
        }),
        (_('Trial Period'), {
            'fields': (
                'trial_start_date',
                'trial_end_date',
                'is_trial_active',
                'trial_amount',
            ),
            'classes': ('collapse',)
        }),
        (_('Auto-Renewal'), {
            'fields': (
                'auto_renewal_enabled',
                'renewal_count',
            )
        }),
        (_('Cancellation'), {
            'fields': (
                'cancelled_at',
                'cancelled_by',
                'cancellation_reason',
                'cancellation_notes',
                'cancel_at_period_end',
            ),
            'classes': ('collapse',)
        }),
        (_('Payment Tracking'), {
            'fields': (
                'total_paid',
                'outstanding_balance',
                'payment_method',
                'payment_gateway',
                'gateway_subscription_id',
            )
        }),
        (_('Dunning Management'), {
            'fields': (
                'failed_payment_count',
                'last_failed_payment_date',
                'next_retry_date',
                'dunning_level',
                'payment_health_display',
            ),
            'classes': ('collapse',)
        }),
        (_('Referral'), {
            'fields': ('referred_by_agent',),
            'classes': ('collapse',)
        }),
        (_('QuickBooks'), {
            'fields': (
                'quickbooks_subscription_id',
                'quickbooks_synced_at',
            ),
            'classes': ('collapse',)
        }),
        (_('Statistics & Lifecycle'), {
            'fields': (
                'usage_stats_display',
                'lifecycle_display',
            ),
            'classes': ('collapse',)
        }),
        (_('Metadata'), {
            'fields': (
                'notes',
                'metadata',
                'created_at',
                'updated_at',
                'created_by',
                'updated_by',
            ),
            'classes': ('collapse',)
        }),
    )

    actions = [
        'activate_subscriptions',
        'pause_subscriptions',
        'cancel_subscriptions',
        'enable_auto_renewal',
        'disable_auto_renewal',
        'retry_failed_payments',
        'send_renewal_reminders',
    ]

    def get_queryset(self, request):
        """Optimize queryset with related objects"""
        qs = super().get_queryset(request)
        return qs.select_related(
            'customer',
            'user',
            'product',
            'product_price',
            'referred_by_agent',
            'cancelled_by',
            'created_by',
            'updated_by',
        ).prefetch_related('transactions')

    # Display Methods
    @admin.display(description='Customer', ordering='customer')
    def customer_link(self, obj):
        """Display customer with link"""
        url = reverse('admin:customers_customer_change', args=[obj.customer.pk])
        return format_html(
            '<a href="{}" title="{}">{}</a>',
            url,
            obj.customer.email,
            obj.customer.get_full_name()
        )

    @admin.display(description='Product', ordering='product')
    def product_link(self, obj):
        """Display product with link"""
        url = reverse('admin:products_product_change', args=[obj.product.pk])
        return format_html('<a href="{}">{}</a>', url, obj.product.name)

    @admin.display(description='Status')
    def status_badge(self, obj):
        """Display status with colored badge"""
        colors = {
            'active': '#28a745',
            'cancelled': '#dc3545',
            'expired': '#6c757d',
            'suspended': '#fd7e14',
            'past_due': '#dc3545',
            'trial': '#007bff',
            'pending': '#ffc107',
        }
        color = colors.get(obj.status, '#000')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; '
            'border-radius: 3px; font-weight: bold; display: inline-block;">{}</span>',
            color,
            obj.get_status_display()
        )

    @admin.display(description='Amount', ordering='amount')
    def amount_display(self, obj):
        """Display amount with currency"""
        return format_html(
            '<strong style="color: #28a745;">{} {}</strong>',
            obj.currency,
            obj.amount
        )

    @admin.display(description='Failed Payments')
    def failed_payments_badge(self, obj):
        """Display failed payments with color coding"""
        if obj.failed_payment_count == 0:
            return format_html(
                '<span style="color: #28a745; font-weight: bold;">✓ 0</span>'
            )
        elif obj.failed_payment_count < 3:
            return format_html(
                '<span style="color: #ffc107; font-weight: bold;">⚠ {}</span>',
                obj.failed_payment_count
            )
        else:
            return format_html(
                '<span style="color: #dc3545; font-weight: bold;">✗ {}</span>',
                obj.failed_payment_count
            )

    @admin.display(description='Auto-Renew')
    def auto_renewal_badge(self, obj):
        """Display auto-renewal status"""
        if obj.auto_renewal_enabled:
            return format_html(
                '<span style="color: #28a745; font-weight: bold;">✓</span>'
            )
        else:
            return format_html(
                '<span style="color: #6c757d;">✗</span>'
            )

    @admin.display(description='Usage Statistics')
    def usage_stats_display(self, obj):
        """Display comprehensive usage stats"""
        from decimal import Decimal

        completed_txns = obj.transactions.filter(status='completed')
        total_paid = completed_txns.aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
        lifetime_days = (timezone.now().date() - obj.start_date.date()).days if obj.start_date else 0

        return format_html(
            '<div style="line-height: 1.8;">'
            '<strong>Total Paid:</strong> <span style="color: #28a745; font-weight: bold;">{} {}</span><br>'
            '<strong>Completed Payments:</strong> {}<br>'
            '<strong>Failed Payments:</strong> <span style="color: {};">{}</span><br>'
            '<strong>Pending Payments:</strong> {}<br>'
            '<strong>Renewal Count:</strong> {}<br>'
            '<strong>Lifetime Days:</strong> {} days<br>'
            '<strong>Avg Monthly Value:</strong> {} {}'
            '</div>',
            obj.currency,
            total_paid,
            completed_txns.count(),
            '#dc3545' if obj.failed_payment_count > 0 else '#6c757d',
            obj.failed_payment_count,
            obj.transactions.filter(status='pending').count(),
            obj.renewal_count,
            lifetime_days,
            obj.currency,
            round((total_paid / (lifetime_days / 30)) if lifetime_days > 0 else 0, 2)
        )

    @admin.display(description='Payment Health')
    def payment_health_display(self, obj):
        """Display payment health indicators"""
        health_color = '#28a745'  # green
        health_status = 'Healthy'

        if obj.failed_payment_count > 0:
            if obj.dunning_level >= 3:
                health_color = '#dc3545'  # red
                health_status = 'Critical'
            else:
                health_color = '#ffc107'  # yellow
                health_status = 'At Risk'

        return format_html(
            '<div style="line-height: 1.8;">'
            '<strong>Status:</strong> <span style="color: {}; font-weight: bold;">{}</span><br>'
            '<strong>Dunning Level:</strong> {} / 5<br>'
            '<strong>Outstanding Balance:</strong> {} {}<br>'
            '<strong>Last Failed:</strong> {}<br>'
            '<strong>Next Retry:</strong> {}'
            '</div>',
            health_color,
            health_status,
            obj.dunning_level,
            obj.currency,
            obj.outstanding_balance,
            obj.last_failed_payment_date.strftime('%Y-%m-%d %H:%M') if obj.last_failed_payment_date else 'N/A',
            obj.next_retry_date.strftime('%Y-%m-%d %H:%M') if obj.next_retry_date else 'N/A'
        )

    @admin.display(description='Lifecycle')
    def lifecycle_display(self, obj):
        """Display lifecycle information"""
        days_until_renewal = None
        if obj.next_billing_date:
            days_until_renewal = (obj.next_billing_date - timezone.now()).days

        return format_html(
            '<div style="line-height: 1.8;">'
            '<strong>Start Date:</strong> {}<br>'
            '<strong>End Date:</strong> {}<br>'
            '<strong>Next Billing:</strong> {}<br>'
            '<strong>Days Until Renewal:</strong> {}<br>'
            '<strong>Trial Active:</strong> {}<br>'
            '<strong>Cancel at Period End:</strong> {}'
            '</div>',
            obj.start_date.strftime('%Y-%m-%d') if obj.start_date else 'N/A',
            obj.end_date.strftime('%Y-%m-%d') if obj.end_date else 'Ongoing',
            obj.next_billing_date.strftime('%Y-%m-%d') if obj.next_billing_date else 'N/A',
            f'{days_until_renewal} days' if days_until_renewal is not None else 'N/A',
            '✓ Yes' if obj.is_trial_active else '✗ No',
            '✓ Yes' if obj.cancel_at_period_end else '✗ No'
        )

    # Bulk Actions
    @admin.action(description='✓ Activate selected subscriptions')
    def activate_subscriptions(self, request, queryset):
        """Activate subscriptions"""
        count = queryset.filter(status__in=['suspended', 'pending']).update(status='active')
        self.message_user(
            request,
            f'{count} subscription(s) activated successfully.',
            level='success'
        )

    @admin.action(description='⏸ Pause selected subscriptions')
    def pause_subscriptions(self, request, queryset):
        """Pause subscriptions"""
        count = queryset.filter(status='active').update(status='suspended')
        self.message_user(
            request,
            f'{count} subscription(s) paused successfully.',
            level='success'
        )

    @admin.action(description='✗ Cancel selected subscriptions')
    def cancel_subscriptions(self, request, queryset):
        """Cancel subscriptions"""
        count = queryset.filter(status__in=['active', 'suspended']).update(
            status='cancelled',
            cancelled_at=timezone.now(),
            cancelled_by=request.user,
            auto_renewal_enabled=False
        )
        self.message_user(
            request,
            f'{count} subscription(s) cancelled successfully.',
            level='warning'
        )

    @admin.action(description='✓ Enable auto-renewal')
    def enable_auto_renewal(self, request, queryset):
        """Enable auto-renewal"""
        count = queryset.filter(status='active').update(auto_renewal_enabled=True)
        self.message_user(
            request,
            f'Auto-renewal enabled for {count} subscription(s).',
            level='success'
        )

    @admin.action(description='✗ Disable auto-renewal')
    def disable_auto_renewal(self, request, queryset):
        """Disable auto-renewal"""
        count = queryset.update(auto_renewal_enabled=False)
        self.message_user(
            request,
            f'Auto-renewal disabled for {count} subscription(s).',
            level='warning'
        )

    @admin.action(description='↻ Retry failed payments')
    def retry_failed_payments(self, request, queryset):
        """Retry failed payments"""
        from apps.subscriptions.tasks import retry_subscription_payment

        failed_subs = queryset.filter(failed_payment_count__gt=0)
        success_count = 0

        for subscription in failed_subs:
            try:
                retry_subscription_payment.delay(str(subscription.id))
                success_count += 1
            except Exception as e:
                self.message_user(
                    request,
                    f'Error retrying payment for {subscription.subscription_number}: {e}',
                    level='error'
                )

        self.message_user(
            request,
            f'Payment retry queued for {success_count} subscription(s).',
            level='success'
        )

    @admin.action(description='✉ Send renewal reminders')
    def send_renewal_reminders(self, request, queryset):
        """Send renewal reminders"""
        from apps.subscriptions.tasks import send_renewal_reminder

        active_subs = queryset.filter(status='active')
        count = 0

        for subscription in active_subs:
            try:
                send_renewal_reminder.delay(str(subscription.id))
                count += 1
            except Exception as e:
                self.message_user(
                    request,
                    f'Error sending reminder for {subscription.subscription_number}: {e}',
                    level='error'
                )

        self.message_user(
            request,
            f'Renewal reminders queued for {count} subscription(s).',
            level='success'
        )


@admin.register(SubscriptionEvent)
class SubscriptionEventAdmin(admin.ModelAdmin):
    """Enhanced Admin for SubscriptionEvent model"""

    list_display = (
        'id',
        'subscription_link',
        'event_type_badge',
        'description_short',
        'timestamp',
        'created_by_display',
    )

    list_filter = (
        'event_type',
        'created_at',
    )

    search_fields = (
        'subscription__subscription_number',
        'description',
    )

    autocomplete_fields = (
        'subscription',
        'transaction',
        'created_by',
    )

    ordering = ('-created_at',)

    list_per_page = 100

    date_hierarchy = 'created_at'

    readonly_fields = (
        'id',
        'subscription',
        'event_type',
        'description',
        'old_value_display',
        'new_value_display',
        'transaction',
        'metadata_display',
        'created_at',
        'created_by',
    )

    fieldsets = (
        (_('Event Information'), {
            'fields': (
                'id',
                'subscription',
                'event_type',
                'description',
                'created_at',
                'created_by',
            )
        }),
        (_('Event Data'), {
            'fields': (
                'old_value_display',
                'new_value_display',
                'metadata_display',
            )
        }),
        (_('Related Objects'), {
            'fields': ('transaction',),
            'classes': ('collapse',)
        }),
    )

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related('subscription', 'transaction', 'created_by')

    def has_add_permission(self, request):
        """Events are created programmatically only"""
        return False

    @admin.display(description='Subscription', ordering='subscription')
    def subscription_link(self, obj):
        """Display subscription with link"""
        url = reverse('admin:subscriptions_subscription_change', args=[obj.subscription.pk])
        return format_html(
            '<a href="{}">{}</a>',
            url,
            obj.subscription.subscription_number
        )

    @admin.display(description='Event Type')
    def event_type_badge(self, obj):
        """Display event type with colored badge"""
        colors = {
            'created': '#007bff',
            'activated': '#28a745',
            'renewed': '#28a745',
            'payment_succeeded': '#28a745',
            'payment_failed': '#dc3545',
            'cancelled': '#dc3545',
            'suspended': '#fd7e14',
            'reactivated': '#17a2b8',
            'expired': '#6c757d',
            'trial_started': '#007bff',
            'trial_ended': '#6c757d',
            'upgraded': '#28a745',
            'downgraded': '#ffc107',
        }
        color = colors.get(obj.event_type, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 2px 8px; '
            'border-radius: 3px; font-size: 11px; font-weight: bold;">{}</span>',
            color,
            obj.get_event_type_display()
        )

    @admin.display(description='Description')
    def description_short(self, obj):
        """Display truncated description"""
        if len(obj.description) > 50:
            return f'{obj.description[:50]}...'
        return obj.description

    @admin.display(description='Timestamp')
    def timestamp(self, obj):
        """Display formatted timestamp"""
        return obj.created_at.strftime('%Y-%m-%d %H:%M:%S')

    @admin.display(description='Created By')
    def created_by_display(self, obj):
        """Display user who created event"""
        if obj.created_by:
            return obj.created_by.get_full_name() or obj.created_by.email
        return 'System'

    @admin.display(description='Old Value')
    def old_value_display(self, obj):
        """Display formatted old value"""
        if obj.old_value:
            return format_html('<pre>{}</pre>', json.dumps(obj.old_value, indent=2))
        return 'N/A'

    @admin.display(description='New Value')
    def new_value_display(self, obj):
        """Display formatted new value"""
        if obj.new_value:
            return format_html('<pre>{}</pre>', json.dumps(obj.new_value, indent=2))
        return 'N/A'

    @admin.display(description='Metadata')
    def metadata_display(self, obj):
        """Display formatted metadata"""
        if obj.metadata:
            return format_html('<pre>{}</pre>', json.dumps(obj.metadata, indent=2))
        return 'N/A'
