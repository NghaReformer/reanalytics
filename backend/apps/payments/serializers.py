"""
Serializers for payment operations
Handles validation and serialization of payment data
"""

from decimal import Decimal
from rest_framework import serializers
from apps.payments.models import (
    StripeCustomer,
    StripePayment,
    StripeSubscription,
    StripeWebhookEvent,
    StripePayout,
    PayPalAccount,
    PayPalPayment,
    PayPalSubscription,
    PayPalWebhookEvent,
    PayPalPayout,
)


class StripeCustomerSerializer(serializers.ModelSerializer):
    """Serializer for Stripe customer data"""

    class Meta:
        model = StripeCustomer
        fields = [
            'id',
            'user',
            'customer',
            'stripe_customer_id',
            'email',
            'default_payment_method',
            'metadata',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class StripePaymentSerializer(serializers.ModelSerializer):
    """Serializer for Stripe payment data"""

    remaining_refundable = serializers.SerializerMethodField()

    class Meta:
        model = StripePayment
        fields = [
            'id',
            'transaction',
            'stripe_payment_intent_id',
            'stripe_charge_id',
            'customer',
            'amount',
            'currency',
            'status',
            'payment_method',
            'payment_method_type',
            'card_brand',
            'card_last4',
            'card_exp_month',
            'card_exp_year',
            'amount_refunded',
            'remaining_refundable',
            'refund_reason',
            'error_code',
            'error_message',
            'stripe_fee',
            'description',
            'statement_descriptor',
            'receipt_url',
            'metadata',
            'created_at',
            'updated_at',
            'succeeded_at',
            'canceled_at'
        ]
        read_only_fields = [
            'id',
            'stripe_payment_intent_id',
            'stripe_charge_id',
            'stripe_fee',
            'receipt_url',
            'created_at',
            'updated_at',
            'succeeded_at',
            'canceled_at'
        ]

    def get_remaining_refundable(self, obj):
        """Calculate remaining refundable amount"""
        return str(obj.remaining_refundable_amount())


class PaymentIntentCreateSerializer(serializers.Serializer):
    """Serializer for creating payment intents"""

    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('0.50'),
        help_text='Payment amount (minimum $0.50)'
    )
    currency = serializers.CharField(
        default='usd',
        max_length=3,
        help_text='Three-letter ISO currency code'
    )
    customer_id = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text='Stripe customer ID'
    )
    payment_method = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text='Payment method ID'
    )
    description = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
        help_text='Payment description'
    )
    statement_descriptor = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=22,
        help_text='Statement descriptor (max 22 chars)'
    )
    capture_method = serializers.ChoiceField(
        choices=['automatic', 'manual'],
        default='automatic',
        help_text='Capture method'
    )
    metadata = serializers.JSONField(
        required=False,
        help_text='Additional metadata'
    )

    def validate_currency(self, value):
        """Validate currency code"""
        return value.lower()


class PaymentConfirmSerializer(serializers.Serializer):
    """Serializer for confirming payments"""

    payment_intent_id = serializers.CharField(
        required=True,
        help_text='Payment intent ID to confirm'
    )


class PaymentCaptureSerializer(serializers.Serializer):
    """Serializer for capturing payments"""

    payment_intent_id = serializers.CharField(
        required=True,
        help_text='Payment intent ID to capture'
    )
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        help_text='Amount to capture (leave empty for full amount)'
    )


class RefundRequestSerializer(serializers.Serializer):
    """Serializer for refund requests"""

    payment_intent_id = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text='Payment intent ID'
    )
    charge_id = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text='Charge ID (alternative to payment_intent_id)'
    )
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        help_text='Amount to refund (leave empty for full refund)'
    )
    reason = serializers.ChoiceField(
        choices=['duplicate', 'fraudulent', 'requested_by_customer'],
        required=False,
        help_text='Reason for refund'
    )
    metadata = serializers.JSONField(
        required=False,
        help_text='Additional metadata'
    )

    def validate(self, data):
        """Ensure either payment_intent_id or charge_id is provided"""
        if not data.get('payment_intent_id') and not data.get('charge_id'):
            raise serializers.ValidationError(
                "Either payment_intent_id or charge_id is required"
            )
        return data


class AttachPaymentMethodSerializer(serializers.Serializer):
    """Serializer for attaching payment methods"""

    payment_method_id = serializers.CharField(
        required=True,
        help_text='Payment method ID to attach'
    )
    customer_id = serializers.CharField(
        required=True,
        help_text='Customer ID to attach to'
    )
    set_as_default = serializers.BooleanField(
        default=False,
        help_text='Set as default payment method'
    )


class StripeSubscriptionSerializer(serializers.ModelSerializer):
    """Serializer for Stripe subscription data"""

    days_until_renewal = serializers.SerializerMethodField()
    is_active = serializers.SerializerMethodField()

    class Meta:
        model = StripeSubscription
        fields = [
            'id',
            'subscription',
            'stripe_subscription_id',
            'stripe_customer_id',
            'stripe_price_id',
            'stripe_product_id',
            'status',
            'current_period_start',
            'current_period_end',
            'cancel_at_period_end',
            'canceled_at',
            'cancel_at',
            'ended_at',
            'trial_start',
            'trial_end',
            'latest_invoice_id',
            'default_payment_method',
            'metadata',
            'created_at',
            'updated_at',
            'days_until_renewal',
            'is_active'
        ]
        read_only_fields = [
            'id',
            'stripe_subscription_id',
            'created_at',
            'updated_at'
        ]

    def get_days_until_renewal(self, obj):
        """Calculate days until renewal"""
        return obj.days_until_renewal()

    def get_is_active(self, obj):
        """Check if subscription is active"""
        return obj.is_active()


class SubscriptionCreateSerializer(serializers.Serializer):
    """Serializer for creating subscriptions"""

    customer_id = serializers.CharField(
        required=True,
        help_text='Stripe customer ID'
    )
    price_id = serializers.CharField(
        required=True,
        help_text='Stripe price ID'
    )
    trial_period_days = serializers.IntegerField(
        required=False,
        min_value=0,
        help_text='Number of trial days'
    )
    metadata = serializers.JSONField(
        required=False,
        help_text='Additional metadata'
    )


class SubscriptionUpdateSerializer(serializers.Serializer):
    """Serializer for updating subscriptions"""

    subscription_id = serializers.CharField(
        required=True,
        help_text='Stripe subscription ID'
    )
    price_id = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text='New price ID (to change plan)'
    )
    metadata = serializers.JSONField(
        required=False,
        help_text='Additional metadata'
    )


class SubscriptionCancelSerializer(serializers.Serializer):
    """Serializer for canceling subscriptions"""

    subscription_id = serializers.CharField(
        required=True,
        help_text='Stripe subscription ID'
    )
    at_period_end = serializers.BooleanField(
        default=False,
        help_text='Cancel at end of current period'
    )
    prorate = serializers.BooleanField(
        default=False,
        help_text='Issue prorated refund'
    )


class StripeWebhookEventSerializer(serializers.ModelSerializer):
    """Serializer for webhook event data"""

    class Meta:
        model = StripeWebhookEvent
        fields = [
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
        read_only_fields = fields


class StripePayoutSerializer(serializers.ModelSerializer):
    """Serializer for Stripe payout data"""

    is_completed = serializers.SerializerMethodField()

    class Meta:
        model = StripePayout
        fields = [
            'id',
            'commission_payment',
            'stripe_payout_id',
            'stripe_account_id',
            'amount',
            'currency',
            'status',
            'arrival_date',
            'destination_type',
            'destination_id',
            'bank_last4',
            'bank_name',
            'failure_code',
            'failure_message',
            'description',
            'metadata',
            'created_at',
            'updated_at',
            'is_completed'
        ]
        read_only_fields = [
            'id',
            'stripe_payout_id',
            'created_at',
            'updated_at'
        ]

    def get_is_completed(self, obj):
        """Check if payout is completed"""
        return obj.is_completed()


class PayoutCreateSerializer(serializers.Serializer):
    """Serializer for creating payouts"""

    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('1.00'),
        help_text='Payout amount (minimum $1.00)'
    )
    currency = serializers.CharField(
        default='usd',
        max_length=3,
        help_text='Three-letter ISO currency code'
    )
    description = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
        help_text='Payout description'
    )
    metadata = serializers.JSONField(
        required=False,
        help_text='Additional metadata'
    )
    destination = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text='Bank account or card ID'
    )

    def validate_currency(self, value):
        """Validate currency code"""
        return value.lower()


class TransactionWithPaymentSerializer(serializers.Serializer):
    """Serializer for creating transaction with payment"""

    # Transaction fields
    customer_id = serializers.UUIDField(
        required=True,
        help_text='Customer UUID'
    )
    product_id = serializers.UUIDField(
        required=False,
        allow_null=True,
        help_text='Product UUID'
    )
    subscription_id = serializers.UUIDField(
        required=False,
        allow_null=True,
        help_text='Subscription UUID'
    )
    transaction_type = serializers.ChoiceField(
        choices=['subscription_charge', 'one_time_purchase'],
        default='one_time_purchase'
    )
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('0.50')
    )
    currency = serializers.CharField(
        default='USD',
        max_length=3
    )
    description = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500
    )

    # Payment fields
    payment_method_id = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text='Stripe payment method ID'
    )
    save_payment_method = serializers.BooleanField(
        default=False,
        help_text='Save payment method for future use'
    )

    # Metadata
    metadata = serializers.JSONField(
        required=False,
        help_text='Additional metadata'
    )


class PaymentMethodSerializer(serializers.Serializer):
    """Serializer for payment method data"""

    id = serializers.CharField()
    type = serializers.CharField()
    card = serializers.DictField(required=False)
    billing_details = serializers.DictField(required=False)
    created = serializers.IntegerField()


# ==================== PAYPAL SERIALIZERS ====================


class PayPalAccountSerializer(serializers.ModelSerializer):
    """Serializer for PayPal account data"""

    class Meta:
        model = PayPalAccount
        fields = [
            'id',
            'user',
            'customer',
            'paypal_customer_id',
            'paypal_email',
            'payer_id',
            'verified',
            'metadata',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class PayPalPaymentSerializer(serializers.Serializer):
    """Serializer for PayPal payment data"""

    from apps.payments.models import PayPalPayment

    remaining_refundable = serializers.SerializerMethodField()

    class Meta:
        model = PayPalPayment
        fields = [
            'id',
            'transaction',
            'paypal_order_id',
            'paypal_capture_id',
            'account',
            'amount',
            'currency',
            'status',
            'payer_id',
            'payer_email',
            'payer_name',
            'amount_refunded',
            'remaining_refundable',
            'refund_reason',
            'error_code',
            'error_message',
            'paypal_fee',
            'description',
            'invoice_id',
            'metadata',
            'created_at',
            'updated_at',
            'completed_at'
        ]
        read_only_fields = [
            'id',
            'paypal_order_id',
            'paypal_capture_id',
            'paypal_fee',
            'created_at',
            'updated_at',
            'completed_at'
        ]

    def get_remaining_refundable(self, obj):
        """Calculate remaining refundable amount"""
        return str(obj.remaining_refundable_amount())


class PayPalOrderCreateSerializer(serializers.Serializer):
    """Serializer for creating PayPal orders"""

    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('0.50'),
        help_text='Payment amount (minimum $0.50)'
    )
    currency = serializers.CharField(
        default='USD',
        max_length=3,
        help_text='Three-letter ISO currency code'
    )
    description = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
        help_text='Payment description'
    )
    invoice_id = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=255,
        help_text='Invoice ID for tracking'
    )
    return_url = serializers.URLField(
        required=False,
        allow_blank=True,
        help_text='Return URL after payment approval'
    )
    cancel_url = serializers.URLField(
        required=False,
        allow_blank=True,
        help_text='Cancel URL if payment is cancelled'
    )
    metadata = serializers.JSONField(
        required=False,
        help_text='Additional metadata (custom_id, soft_descriptor)'
    )

    def validate_currency(self, value):
        """Validate currency code"""
        return value.upper()


class PayPalCaptureOrderSerializer(serializers.Serializer):
    """Serializer for capturing PayPal orders"""

    order_id = serializers.CharField(
        required=True,
        help_text='PayPal order ID to capture'
    )


class PayPalRefundSerializer(serializers.Serializer):
    """Serializer for PayPal refund requests"""

    capture_id = serializers.CharField(
        required=True,
        help_text='PayPal capture ID to refund'
    )
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        help_text='Amount to refund (leave empty for full refund)'
    )
    currency = serializers.CharField(
        default='USD',
        max_length=3,
        help_text='Three-letter ISO currency code'
    )
    note_to_payer = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
        help_text='Note to the payer'
    )
    invoice_id = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=255,
        help_text='Invoice ID for the refund'
    )

    def validate_currency(self, value):
        """Validate currency code"""
        return value.upper()


class PayPalSubscriptionSerializer(serializers.Serializer):
    """Serializer for PayPal subscription data"""

    from apps.payments.models import PayPalSubscription

    days_until_renewal = serializers.SerializerMethodField()
    is_active = serializers.SerializerMethodField()

    class Meta:
        model = PayPalSubscription
        fields = [
            'id',
            'subscription',
            'paypal_subscription_id',
            'paypal_plan_id',
            'paypal_payer_id',
            'status',
            'start_time',
            'next_billing_time',
            'last_payment_date',
            'last_payment_amount',
            'failed_payment_count',
            'metadata',
            'created_at',
            'updated_at',
            'days_until_renewal',
            'is_active'
        ]
        read_only_fields = [
            'id',
            'paypal_subscription_id',
            'created_at',
            'updated_at'
        ]

    def get_days_until_renewal(self, obj):
        """Calculate days until renewal"""
        return obj.days_until_renewal()

    def get_is_active(self, obj):
        """Check if subscription is active"""
        return obj.is_active()


class PayPalBillingPlanCreateSerializer(serializers.Serializer):
    """Serializer for creating PayPal billing plans"""

    product_id = serializers.CharField(
        required=True,
        help_text='PayPal product ID'
    )
    name = serializers.CharField(
        required=True,
        max_length=255,
        help_text='Plan name'
    )
    description = serializers.CharField(
        required=True,
        max_length=500,
        help_text='Plan description'
    )
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('0.01'),
        help_text='Billing amount'
    )
    currency = serializers.CharField(
        default='USD',
        max_length=3,
        help_text='Three-letter ISO currency code'
    )
    interval_unit = serializers.ChoiceField(
        choices=['DAY', 'WEEK', 'MONTH', 'YEAR'],
        default='MONTH',
        help_text='Billing interval unit'
    )
    interval_count = serializers.IntegerField(
        default=1,
        min_value=1,
        help_text='Number of intervals'
    )
    total_cycles = serializers.IntegerField(
        default=0,
        min_value=0,
        help_text='Total billing cycles (0 = infinite)'
    )

    def validate_currency(self, value):
        """Validate currency code"""
        return value.upper()


class PayPalSubscriptionCreateSerializer(serializers.Serializer):
    """Serializer for creating PayPal subscriptions"""

    plan_id = serializers.CharField(
        required=True,
        help_text='PayPal billing plan ID'
    )
    return_url = serializers.URLField(
        required=False,
        allow_blank=True,
        help_text='Return URL after subscription approval'
    )
    cancel_url = serializers.URLField(
        required=False,
        allow_blank=True,
        help_text='Cancel URL if subscription is cancelled'
    )
    custom_id = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=255,
        help_text='Custom ID for tracking'
    )


class PayPalSubscriptionCancelSerializer(serializers.Serializer):
    """Serializer for canceling PayPal subscriptions"""

    subscription_id = serializers.CharField(
        required=True,
        help_text='PayPal subscription ID'
    )
    reason = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
        help_text='Reason for cancellation'
    )


class PayPalWebhookEventSerializer(serializers.Serializer):
    """Serializer for PayPal webhook event data"""

    from apps.payments.models import PayPalWebhookEvent

    class Meta:
        model = PayPalWebhookEvent
        fields = [
            'id',
            'paypal_event_id',
            'event_type',
            'event_version',
            'data',
            'processed',
            'processed_at',
            'error_message',
            'retry_count',
            'verified',
            'created_at',
            'paypal_created_at'
        ]
        read_only_fields = fields


class PayPalPayoutSerializer(serializers.ModelSerializer):
    """Serializer for PayPal payout data"""

    is_completed = serializers.SerializerMethodField()

    class Meta:
        model = PayPalPayout
        fields = [
            'id',
            'commission_payment',
            'paypal_payout_batch_id',
            'paypal_payout_item_id',
            'amount',
            'currency',
            'status',
            'transaction_status',
            'recipient_type',
            'recipient_value',
            'error_code',
            'error_message',
            'paypal_fee',
            'links',
            'description',
            'metadata',
            'created_at',
            'updated_at',
            'processed_at',
            'is_completed'
        ]
        read_only_fields = [
            'id',
            'paypal_payout_batch_id',
            'paypal_payout_item_id',
            'created_at',
            'updated_at',
            'processed_at'
        ]

    def get_is_completed(self, obj):
        """Check if payout is completed"""
        return obj.is_completed()


class PayPalPayoutCreateSerializer(serializers.Serializer):
    """Serializer for creating PayPal payouts"""

    recipient_email = serializers.EmailField(
        required=True,
        help_text='Recipient PayPal email address'
    )
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('1.00'),
        help_text='Payout amount (minimum $1.00)'
    )
    currency = serializers.CharField(
        default='USD',
        max_length=3,
        help_text='Three-letter ISO currency code'
    )
    note = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
        help_text='Note to recipient'
    )
    sender_batch_id = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=255,
        help_text='Unique batch ID from sender'
    )
    email_subject = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=255,
        help_text='Email subject line'
    )
    email_message = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
        help_text='Email message to recipient'
    )

    def validate_currency(self, value):
        """Validate currency code"""
        return value.upper()
