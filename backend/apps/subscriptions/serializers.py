"""
Serializers for subscriptions app
Comprehensive serializers with full CRUD, nested relationships, and computed fields
"""

from rest_framework import serializers
from django.db.models import Sum
from django.utils import timezone
from decimal import Decimal
from datetime import timedelta
from apps.core.validators import validate_currency_amount, validate_date_range

from .models import Subscription, SubscriptionEvent
from apps.customers.serializers import CustomerBasicSerializer
from apps.products.serializers import ProductListSerializer


class SubscriptionEventSerializer(serializers.ModelSerializer):
    """Serializer for subscription events"""

    event_type_display = serializers.CharField(source='get_event_type_display', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True, allow_null=True)
    transaction_number = serializers.CharField(source='transaction.transaction_number', read_only=True, allow_null=True)

    class Meta:
        model = SubscriptionEvent
        fields = [
            'id', 'subscription', 'event_type', 'event_type_display',
            'description', 'old_value', 'new_value', 'transaction',
            'transaction_number', 'metadata', 'created_at',
            'created_by', 'created_by_name'
        ]
        read_only_fields = ['id', 'created_at']


class SubscriptionListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for list views"""

    customer_name = serializers.CharField(source='customer.get_full_name', read_only=True)
    customer_email = serializers.EmailField(source='customer.email', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    billing_period_display = serializers.CharField(source='get_billing_period_display', read_only=True)

    days_until_renewal = serializers.SerializerMethodField()
    is_expiring_soon = serializers.SerializerMethodField()
    is_past_due = serializers.SerializerMethodField()

    class Meta:
        model = Subscription
        fields = [
            'id', 'subscription_number', 'customer', 'customer_name', 'customer_email',
            'product', 'product_name', 'status', 'status_display',
            'billing_period', 'billing_period_display', 'start_date', 'end_date',
            'next_billing_date', 'amount', 'currency', 'failed_payment_count',
            'auto_renewal_enabled', 'days_until_renewal', 'is_expiring_soon',
            'is_past_due', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'subscription_number', 'created_at', 'updated_at']

    def get_days_until_renewal(self, obj):
        """Calculate days until next renewal"""
        if obj.next_billing_date:
            delta = obj.next_billing_date - timezone.now()
            return delta.days
        return None

    def get_is_expiring_soon(self, obj):
        """Check if subscription is expiring within 7 days"""
        days = self.get_days_until_renewal(obj)
        return days is not None and 0 < days <= 7 and obj.status == 'active'

    def get_is_past_due(self, obj):
        """Check if subscription has past due payments"""
        return obj.status == 'past_due' or (
            obj.failed_payment_count > 0 and obj.outstanding_balance > 0
        )


class SubscriptionDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer with nested relationships and statistics"""

    # Nested relationships
    customer = CustomerBasicSerializer(read_only=True)
    product = ProductListSerializer(read_only=True)

    # Display fields
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    billing_period_display = serializers.CharField(source='get_billing_period_display', read_only=True)
    cancellation_reason_display = serializers.CharField(
        source='get_cancellation_reason_display',
        read_only=True,
        allow_null=True
    )

    # Referring agent info
    referred_by_agent = serializers.SerializerMethodField()

    # Payment history
    payment_history = serializers.SerializerMethodField()

    # Usage statistics
    usage_stats = serializers.SerializerMethodField()

    # Recent events
    recent_events = serializers.SerializerMethodField()

    # Computed fields
    days_until_renewal = serializers.SerializerMethodField()
    is_expiring_soon = serializers.SerializerMethodField()
    is_active = serializers.SerializerMethodField()
    lifetime_days = serializers.SerializerMethodField()

    class Meta:
        model = Subscription
        fields = [
            # IDs and numbers
            'id', 'subscription_number',

            # Relationships
            'customer', 'user', 'product', 'product_price',

            # Status
            'status', 'status_display',

            # Billing
            'billing_period', 'billing_period_display', 'billing_interval_days',
            'currency', 'amount', 'setup_fee', 'trial_amount',

            # Dates
            'start_date', 'end_date', 'next_billing_date', 'last_billing_date',
            'current_period_start', 'current_period_end',

            # Trial
            'trial_start_date', 'trial_end_date', 'is_trial_active',

            # Auto-renewal
            'auto_renewal_enabled', 'renewal_count',

            # Cancellation
            'cancelled_at', 'cancelled_by', 'cancellation_reason',
            'cancellation_reason_display', 'cancellation_notes', 'cancel_at_period_end',

            # Dunning
            'failed_payment_count', 'last_failed_payment_date', 'next_retry_date',
            'dunning_level', 'outstanding_balance',

            # Payment tracking
            'total_paid', 'payment_method', 'payment_gateway', 'gateway_subscription_id',

            # QuickBooks
            'quickbooks_subscription_id', 'quickbooks_synced_at',

            # Referral
            'referred_by_agent',

            # Notifications
            'next_billing_notification_sent', 'expiry_notification_sent',

            # Metadata
            'metadata', 'notes',

            # Timestamps
            'created_at', 'updated_at', 'created_by', 'updated_by',

            # Computed fields
            'days_until_renewal', 'is_expiring_soon', 'is_active', 'lifetime_days',

            # Related data
            'payment_history', 'usage_stats', 'recent_events'
        ]
        read_only_fields = [
            'id', 'subscription_number', 'created_at', 'updated_at',
            'cancelled_at', 'total_paid', 'outstanding_balance',
            'failed_payment_count', 'last_failed_payment_date',
            'renewal_count', 'quickbooks_synced_at'
        ]

    def get_referred_by_agent(self, obj):
        """Get referring agent information"""
        if obj.referred_by_agent:
            return {
                'id': str(obj.referred_by_agent.id),
                'agent_code': obj.referred_by_agent.agent_code,
                'name': obj.referred_by_agent.user.get_full_name() if obj.referred_by_agent.user else None,
                'email': obj.referred_by_agent.user.email if obj.referred_by_agent.user else None
            }
        return None

    def get_payment_history(self, obj):
        """Get last 5 transactions for this subscription"""
        transactions = obj.transactions.select_related('customer').order_by('-created_at')[:5]
        return [{
            'id': str(txn.id),
            'transaction_number': txn.transaction_number,
            'amount': str(txn.total_amount),
            'status': txn.status,
            'payment_method': txn.payment_method,
            'created_at': txn.created_at.isoformat()
        } for txn in transactions]

    def get_usage_stats(self, obj):
        """Calculate subscription usage metrics"""
        # Get transaction statistics
        completed_transactions = obj.transactions.filter(status='completed')
        total_paid = completed_transactions.aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')

        return {
            'total_payments': completed_transactions.count(),
            'total_amount_paid': str(total_paid),
            'failed_payments': obj.failed_payment_count,
            'lifetime_days': (timezone.now().date() - obj.start_date.date()).days if obj.start_date else 0,
            'renewal_count': obj.renewal_count,
            'average_payment': str(total_paid / completed_transactions.count()) if completed_transactions.count() > 0 else '0.00'
        }

    def get_recent_events(self, obj):
        """Get last 5 events for this subscription"""
        events = obj.events.select_related('created_by').order_by('-created_at')[:5]
        return SubscriptionEventSerializer(events, many=True).data

    def get_days_until_renewal(self, obj):
        """Calculate days until next renewal"""
        if obj.next_billing_date:
            delta = obj.next_billing_date - timezone.now()
            return delta.days
        return None

    def get_is_expiring_soon(self, obj):
        """Check if subscription is expiring within 7 days"""
        days = self.get_days_until_renewal(obj)
        return days is not None and 0 < days <= 7 and obj.status == 'active'

    def get_is_active(self, obj):
        """Check if subscription is currently active"""
        return obj.is_active()

    def get_lifetime_days(self, obj):
        """Calculate lifetime days of subscription"""
        if obj.start_date:
            return (timezone.now().date() - obj.start_date.date()).days
        return 0


class SubscriptionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating subscriptions"""

    class Meta:
        model = Subscription
        fields = [
            'customer', 'user', 'product', 'product_price',
            'billing_period', 'billing_interval_days', 'start_date',
            'trial_start_date', 'trial_end_date', 'is_trial_active',
            'trial_amount', 'referred_by_agent', 'payment_method',
            'payment_gateway', 'notes', 'metadata', 'auto_renewal_enabled'
        ]

    def validate_trial_amount(self, value):
        """Validate trial amount"""
        if value is not None:
            try:
                validate_currency_amount(value, min_amount=0, max_amount=100000, decimal_places=2)
            except Exception as e:
                raise serializers.ValidationError(str(e))
        return value

    def validate(self, data):
        """Validate subscription creation"""
        customer = data.get('customer')
        product = data.get('product')

        # Check for existing active subscription with same product
        if customer and product:
            existing = Subscription.objects.filter(
                customer=customer,
                product=product,
                status__in=['active', 'trial']
            ).exists()

            if existing:
                raise serializers.ValidationError(
                    f"Customer already has an active subscription for {product.name}"
                )

        # Validate trial dates
        trial_start = data.get('trial_start_date')
        trial_end = data.get('trial_end_date')
        if trial_start and trial_end:
            try:
                validate_date_range(trial_start, trial_end, allow_equal=False)
            except Exception as e:
                raise serializers.ValidationError({
                    'trial_end_date': str(e)
                })

        # Validate billing period
        billing_period = data.get('billing_period')
        billing_interval_days = data.get('billing_interval_days')
        if billing_period == 'custom' and not billing_interval_days:
            raise serializers.ValidationError(
                "billing_interval_days is required when billing_period is 'custom'"
            )

        # Validate billing interval if provided
        if billing_interval_days is not None and billing_interval_days < 1:
            raise serializers.ValidationError({
                'billing_interval_days': 'Billing interval must be at least 1 day.'
            })

        return data

    def create(self, validated_data):
        """Create subscription with generated subscription number"""
        from django.utils.crypto import get_random_string

        # Generate unique subscription number
        while True:
            subscription_number = f"SUB-{timezone.now().strftime('%Y%m')}-{get_random_string(8, '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ')}"
            if not Subscription.objects.filter(subscription_number=subscription_number).exists():
                break

        validated_data['subscription_number'] = subscription_number

        # Set initial status based on trial
        if validated_data.get('is_trial_active'):
            validated_data['status'] = 'trial'
        else:
            validated_data['status'] = 'active'

        # Calculate pricing from product_price if available
        product_price = validated_data.get('product_price')
        if product_price:
            validated_data['amount'] = product_price.amount
            validated_data['currency'] = product_price.currency
            validated_data['setup_fee'] = product_price.setup_fee

        # Set initial billing date
        start_date = validated_data.get('start_date', timezone.now())
        billing_period = validated_data.get('billing_period', 'monthly')

        if validated_data.get('is_trial_active') and validated_data.get('trial_end_date'):
            validated_data['next_billing_date'] = validated_data['trial_end_date']
        else:
            # Calculate first billing date
            if billing_period == 'monthly':
                validated_data['next_billing_date'] = start_date + timedelta(days=30)
            elif billing_period == 'quarterly':
                validated_data['next_billing_date'] = start_date + timedelta(days=90)
            elif billing_period == 'annual':
                validated_data['next_billing_date'] = start_date + timedelta(days=365)
            elif validated_data.get('billing_interval_days'):
                validated_data['next_billing_date'] = start_date + timedelta(days=validated_data['billing_interval_days'])

        validated_data['current_period_start'] = start_date
        validated_data['current_period_end'] = validated_data['next_billing_date']

        # Create subscription
        subscription = super().create(validated_data)

        # Create creation event
        SubscriptionEvent.objects.create(
            subscription=subscription,
            event_type='created',
            description='Subscription created',
            created_by=self.context.get('request').user if self.context.get('request') else None,
            metadata={
                'billing_period': subscription.billing_period,
                'amount': str(subscription.amount),
                'currency': subscription.currency
            }
        )

        return subscription


class SubscriptionUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating subscriptions"""

    class Meta:
        model = Subscription
        fields = [
            'billing_period', 'billing_interval_days', 'auto_renewal_enabled',
            'payment_method', 'payment_gateway', 'notes', 'metadata'
        ]

    def validate_billing_period(self, value):
        """Validate billing period change"""
        if value == 'custom' and not self.initial_data.get('billing_interval_days'):
            raise serializers.ValidationError(
                "billing_interval_days is required when billing_period is 'custom'"
            )
        return value

    def update(self, instance, validated_data):
        """Update subscription with event logging"""
        # Track changes
        old_values = {
            'billing_period': instance.billing_period,
            'auto_renewal_enabled': instance.auto_renewal_enabled,
            'payment_method': instance.payment_method
        }

        # Update instance
        instance = super().update(instance, validated_data)

        # Create update event
        new_values = {
            'billing_period': instance.billing_period,
            'auto_renewal_enabled': instance.auto_renewal_enabled,
            'payment_method': instance.payment_method
        }

        if old_values != new_values:
            SubscriptionEvent.objects.create(
                subscription=instance,
                event_type='reactivated',  # Using existing event type
                description='Subscription updated',
                old_value=old_values,
                new_value=new_values,
                created_by=self.context.get('request').user if self.context.get('request') else None
            )

        return instance


class SubscriptionActionSerializer(serializers.Serializer):
    """Base serializer for subscription actions"""
    reason = serializers.CharField(required=False, allow_blank=True, max_length=500)


class SubscriptionCancelSerializer(SubscriptionActionSerializer):
    """Serializer for cancel action"""
    immediate = serializers.BooleanField(default=False)


class SubscriptionUpgradeDowngradeSerializer(serializers.Serializer):
    """Serializer for upgrade/downgrade actions"""
    product_id = serializers.UUIDField(required=True)

    def validate_product_id(self, value):
        """Validate product exists"""
        from apps.products.models import Product
        try:
            Product.objects.get(id=value)
        except Product.DoesNotExist:
            raise serializers.ValidationError("Product not found")
        return value
