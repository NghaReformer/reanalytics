"""
Django admin for payment models
Provides admin interface with custom actions and filters
"""

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.conf import settings
from apps.payments.models import (
    StripeCustomer,
    StripePayment,
    StripeSubscription,
    StripeWebhookEvent,
    StripePayout
)
from apps.payments.tasks import process_stripe_webhook


@admin.register(StripeCustomer)
class StripeCustomerAdmin(admin.ModelAdmin):
    """Admin for Stripe customers"""

    list_display = [
        'stripe_customer_id',
        'email',
        'user_link',
        'customer_link',
        'has_default_payment',
        'created_at'
    ]
    list_filter = ['created_at']
    search_fields = [
        'stripe_customer_id',
        'email',
        'user__email',
        'customer__email'
    ]
    readonly_fields = [
        'id',
        'stripe_customer_id',
        'created_at',
        'updated_at',
        'stripe_dashboard_link'
    ]
    fieldsets = (
        ('Basic Information', {
            'fields': (
                'id',
                'stripe_customer_id',
                'stripe_dashboard_link',
                'email'
            )
        }),
        ('Relationships', {
            'fields': ('user', 'customer')
        }),
        ('Payment Methods', {
            'fields': ('default_payment_method',)
        }),
        ('Metadata', {
            'fields': ('metadata',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def user_link(self, obj):
        """Link to user"""
        if obj.user:
            url = reverse('admin:users_user_change', args=[obj.user.id])
            return format_html('<a href="{}">{}</a>', url, obj.user.email)
        return '-'
    user_link.short_description = 'User'

    def customer_link(self, obj):
        """Link to customer"""
        if obj.customer:
            url = reverse('admin:customers_customer_change', args=[obj.customer.id])
            return format_html('<a href="{}">{}</a>', url, obj.customer.email)
        return '-'
    customer_link.short_description = 'Customer'

    def has_default_payment(self, obj):
        """Check if has default payment method"""
        return bool(obj.default_payment_method)
    has_default_payment.boolean = True
    has_default_payment.short_description = 'Default Payment'

    def stripe_dashboard_link(self, obj):
        """Link to Stripe dashboard"""
        if obj.stripe_customer_id:
            base_url = 'https://dashboard.stripe.com'
            if settings.DEBUG:
                base_url += '/test'
            url = f"{base_url}/customers/{obj.stripe_customer_id}"
            return format_html('<a href="{}" target="_blank">View in Stripe Dashboard</a>', url)
        return '-'
    stripe_dashboard_link.short_description = 'Stripe Dashboard'


@admin.register(StripePayment)
class StripePaymentAdmin(admin.ModelAdmin):
    """Admin for Stripe payments"""

    list_display = [
        'stripe_payment_intent_id',
        'customer_email',
        'amount_display',
        'status_badge',
        'payment_method_type',
        'card_info',
        'created_at'
    ]
    list_filter = [
        'status',
        'payment_method_type',
        'currency',
        'created_at'
    ]
    search_fields = [
        'stripe_payment_intent_id',
        'stripe_charge_id',
        'customer__email',
        'customer__user__email'
    ]
    readonly_fields = [
        'id',
        'stripe_payment_intent_id',
        'stripe_charge_id',
        'created_at',
        'updated_at',
        'succeeded_at',
        'canceled_at',
        'stripe_dashboard_link',
        'receipt_link'
    ]
    fieldsets = (
        ('Payment Information', {
            'fields': (
                'id',
                'stripe_payment_intent_id',
                'stripe_charge_id',
                'stripe_dashboard_link',
                'status'
            )
        }),
        ('Amount Details', {
            'fields': (
                'amount',
                'currency',
                'amount_refunded',
                'stripe_fee'
            )
        }),
        ('Customer & Transaction', {
            'fields': (
                'customer',
                'transaction'
            )
        }),
        ('Payment Method', {
            'fields': (
                'payment_method',
                'payment_method_type',
                'card_brand',
                'card_last4',
                'card_exp_month',
                'card_exp_year'
            )
        }),
        ('Refund Information', {
            'fields': ('refund_reason',),
            'classes': ('collapse',)
        }),
        ('Error Information', {
            'fields': (
                'error_code',
                'error_message'
            ),
            'classes': ('collapse',)
        }),
        ('Additional Details', {
            'fields': (
                'description',
                'statement_descriptor',
                'receipt_url',
                'receipt_link',
                'metadata'
            ),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': (
                'created_at',
                'updated_at',
                'succeeded_at',
                'canceled_at'
            ),
            'classes': ('collapse',)
        }),
    )

    def customer_email(self, obj):
        """Display customer email"""
        return obj.customer.email
    customer_email.short_description = 'Customer'

    def amount_display(self, obj):
        """Display formatted amount"""
        return f"{obj.amount} {obj.currency.upper()}"
    amount_display.short_description = 'Amount'

    def status_badge(self, obj):
        """Display status with color"""
        colors = {
            'succeeded': 'green',
            'failed': 'red',
            'canceled': 'orange',
            'pending': 'blue',
            'refunded': 'purple'
        }
        color = colors.get(obj.status, 'gray')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.status.upper()
        )
    status_badge.short_description = 'Status'

    def card_info(self, obj):
        """Display card information"""
        if obj.card_brand and obj.card_last4:
            return f"{obj.card_brand} ****{obj.card_last4}"
        return '-'
    card_info.short_description = 'Card'

    def stripe_dashboard_link(self, obj):
        """Link to Stripe dashboard"""
        if obj.stripe_payment_intent_id:
            base_url = 'https://dashboard.stripe.com'
            if settings.DEBUG:
                base_url += '/test'
            url = f"{base_url}/payments/{obj.stripe_payment_intent_id}"
            return format_html('<a href="{}" target="_blank">View in Stripe Dashboard</a>', url)
        return '-'
    stripe_dashboard_link.short_description = 'Stripe Dashboard'

    def receipt_link(self, obj):
        """Link to receipt"""
        if obj.receipt_url:
            return format_html('<a href="{}" target="_blank">View Receipt</a>', obj.receipt_url)
        return '-'
    receipt_link.short_description = 'Receipt'

    actions = ['retry_failed_payments']

    def retry_failed_payments(self, request, queryset):
        """Retry failed payments"""
        failed_payments = queryset.filter(status='failed')
        count = failed_payments.count()
        # Implementation would depend on business logic
        self.message_user(request, f"Would retry {count} failed payments")
    retry_failed_payments.short_description = "Retry failed payments"


@admin.register(StripeSubscription)
class StripeSubscriptionAdmin(admin.ModelAdmin):
    """Admin for Stripe subscriptions"""

    list_display = [
        'stripe_subscription_id',
        'subscription_link',
        'status_badge',
        'current_period_display',
        'cancel_at_period_end',
        'created_at'
    ]
    list_filter = [
        'status',
        'cancel_at_period_end',
        'created_at'
    ]
    search_fields = [
        'stripe_subscription_id',
        'stripe_customer_id',
        'subscription__subscription_number'
    ]
    readonly_fields = [
        'id',
        'stripe_subscription_id',
        'created_at',
        'updated_at',
        'stripe_dashboard_link'
    ]
    fieldsets = (
        ('Subscription Information', {
            'fields': (
                'id',
                'stripe_subscription_id',
                'stripe_dashboard_link',
                'subscription',
                'status'
            )
        }),
        ('Stripe IDs', {
            'fields': (
                'stripe_customer_id',
                'stripe_price_id',
                'stripe_product_id'
            )
        }),
        ('Billing Period', {
            'fields': (
                'current_period_start',
                'current_period_end'
            )
        }),
        ('Trial Period', {
            'fields': (
                'trial_start',
                'trial_end'
            ),
            'classes': ('collapse',)
        }),
        ('Cancellation', {
            'fields': (
                'cancel_at_period_end',
                'canceled_at',
                'cancel_at',
                'ended_at'
            ),
            'classes': ('collapse',)
        }),
        ('Additional Details', {
            'fields': (
                'latest_invoice_id',
                'default_payment_method',
                'metadata'
            ),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': (
                'created_at',
                'updated_at'
            ),
            'classes': ('collapse',)
        }),
    )

    def subscription_link(self, obj):
        """Link to subscription"""
        if obj.subscription:
            url = reverse('admin:subscriptions_subscription_change', args=[obj.subscription.id])
            return format_html('<a href="{}">{}</a>', url, obj.subscription.subscription_number)
        return '-'
    subscription_link.short_description = 'Subscription'

    def status_badge(self, obj):
        """Display status with color"""
        colors = {
            'active': 'green',
            'trialing': 'blue',
            'canceled': 'red',
            'past_due': 'orange',
            'incomplete': 'gray'
        }
        color = colors.get(obj.status, 'gray')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.status.upper()
        )
    status_badge.short_description = 'Status'

    def current_period_display(self, obj):
        """Display current period"""
        if obj.current_period_start and obj.current_period_end:
            return f"{obj.current_period_start.strftime('%Y-%m-%d')} to {obj.current_period_end.strftime('%Y-%m-%d')}"
        return '-'
    current_period_display.short_description = 'Current Period'

    def stripe_dashboard_link(self, obj):
        """Link to Stripe dashboard"""
        if obj.stripe_subscription_id:
            base_url = 'https://dashboard.stripe.com'
            if settings.DEBUG:
                base_url += '/test'
            url = f"{base_url}/subscriptions/{obj.stripe_subscription_id}"
            return format_html('<a href="{}" target="_blank">View in Stripe Dashboard</a>', url)
        return '-'
    stripe_dashboard_link.short_description = 'Stripe Dashboard'


@admin.register(StripeWebhookEvent)
class StripeWebhookEventAdmin(admin.ModelAdmin):
    """Admin for Stripe webhook events"""

    list_display = [
        'stripe_event_id',
        'event_type',
        'processed_badge',
        'retry_count',
        'created_at'
    ]
    list_filter = [
        'event_type',
        'processed',
        'created_at'
    ]
    search_fields = [
        'stripe_event_id',
        'event_type'
    ]
    readonly_fields = [
        'id',
        'stripe_event_id',
        'event_type',
        'data',
        'processed',
        'processed_at',
        'error_message',
        'retry_count',
        'api_version',
        'created_at',
        'stripe_created_at'
    ]
    fieldsets = (
        ('Event Information', {
            'fields': (
                'id',
                'stripe_event_id',
                'event_type',
                'api_version'
            )
        }),
        ('Processing Status', {
            'fields': (
                'processed',
                'processed_at',
                'retry_count',
                'error_message'
            )
        }),
        ('Event Data', {
            'fields': ('data',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': (
                'created_at',
                'stripe_created_at'
            )
        }),
    )

    def processed_badge(self, obj):
        """Display processed status"""
        if obj.processed:
            return format_html('<span style="color: green;">✓ Processed</span>')
        else:
            return format_html('<span style="color: red;">✗ Not Processed</span>')
    processed_badge.short_description = 'Status'

    actions = ['retry_failed_events']

    def retry_failed_events(self, request, queryset):
        """Retry failed webhook events"""
        failed_events = queryset.filter(processed=False)
        count = 0
        for event in failed_events:
            process_stripe_webhook.delay(event.data)
            count += 1
        self.message_user(request, f"Scheduled retry for {count} events")
    retry_failed_events.short_description = "Retry failed events"


@admin.register(StripePayout)
class StripePayoutAdmin(admin.ModelAdmin):
    """Admin for Stripe payouts"""

    list_display = [
        'stripe_payout_id',
        'commission_payment_link',
        'amount_display',
        'status_badge',
        'arrival_date',
        'bank_info',
        'created_at'
    ]
    list_filter = [
        'status',
        'currency',
        'arrival_date',
        'created_at'
    ]
    search_fields = [
        'stripe_payout_id',
        'commission_payment__payment_number'
    ]
    readonly_fields = [
        'id',
        'stripe_payout_id',
        'created_at',
        'updated_at',
        'stripe_dashboard_link'
    ]
    fieldsets = (
        ('Payout Information', {
            'fields': (
                'id',
                'stripe_payout_id',
                'stripe_dashboard_link',
                'commission_payment',
                'status'
            )
        }),
        ('Amount Details', {
            'fields': (
                'amount',
                'currency',
                'arrival_date'
            )
        }),
        ('Destination', {
            'fields': (
                'stripe_account_id',
                'destination_type',
                'destination_id',
                'bank_last4',
                'bank_name'
            )
        }),
        ('Failure Information', {
            'fields': (
                'failure_code',
                'failure_message'
            ),
            'classes': ('collapse',)
        }),
        ('Additional Details', {
            'fields': (
                'description',
                'metadata'
            ),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': (
                'created_at',
                'updated_at'
            ),
            'classes': ('collapse',)
        }),
    )

    def commission_payment_link(self, obj):
        """Link to commission payment"""
        if obj.commission_payment:
            url = reverse('admin:commissions_commissionpayment_change', args=[obj.commission_payment.id])
            return format_html('<a href="{}">{}</a>', url, obj.commission_payment.payment_number)
        return '-'
    commission_payment_link.short_description = 'Commission Payment'

    def amount_display(self, obj):
        """Display formatted amount"""
        return f"{obj.amount} {obj.currency.upper()}"
    amount_display.short_description = 'Amount'

    def status_badge(self, obj):
        """Display status with color"""
        colors = {
            'paid': 'green',
            'pending': 'blue',
            'in_transit': 'orange',
            'failed': 'red',
            'canceled': 'gray'
        }
        color = colors.get(obj.status, 'gray')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.status.upper()
        )
    status_badge.short_description = 'Status'

    def bank_info(self, obj):
        """Display bank information"""
        if obj.bank_name and obj.bank_last4:
            return f"{obj.bank_name} ****{obj.bank_last4}"
        return '-'
    bank_info.short_description = 'Bank'

    def stripe_dashboard_link(self, obj):
        """Link to Stripe dashboard"""
        if obj.stripe_payout_id:
            base_url = 'https://dashboard.stripe.com'
            if settings.DEBUG:
                base_url += '/test'
            url = f"{base_url}/payouts/{obj.stripe_payout_id}"
            return format_html('<a href="{}" target="_blank">View in Stripe Dashboard</a>', url)
        return '-'
    stripe_dashboard_link.short_description = 'Stripe Dashboard'
