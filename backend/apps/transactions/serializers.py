"""
Serializers for transactions app
Enhanced with comprehensive nested data and computed fields
"""

from rest_framework import serializers
from django.db.models import Sum
from decimal import Decimal
from apps.core.validators import (
    validate_currency_amount,
    validate_percentage,
    validate_commission_rates_total
)
from .models import Transaction


class TransactionBasicSerializer(serializers.ModelSerializer):
    """
    Basic transaction serializer for nested references and quick lookups.
    Optimized for performance with minimal fields.
    """

    customer_name = serializers.CharField(source='customer.get_full_name', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    amount_formatted = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = [
            'id', 'transaction_number', 'customer_name', 'product_name',
            'transaction_type', 'status', 'status_display',
            'currency', 'total_amount', 'amount_formatted',
            'created_at', 'completed_at'
        ]
        read_only_fields = ['id', 'transaction_number']

    def get_amount_formatted(self, obj):
        """Format amount with currency symbol"""
        currency_symbols = {
            'USD': '$',
            'EUR': '€',
            'GBP': '£',
            'JPY': '¥',
        }
        symbol = currency_symbols.get(obj.currency, obj.currency)
        return f"{symbol}{obj.total_amount:.2f}"


class TransactionListSerializer(serializers.ModelSerializer):
    """
    Serializer for transaction list view with essential fields.
    Optimized for list endpoints with moderate detail.
    """

    # Customer information
    customer_name = serializers.CharField(source='customer.get_full_name', read_only=True)
    customer_email = serializers.EmailField(source='customer.email', read_only=True)

    # Agent information
    referred_by_agent = serializers.SerializerMethodField()

    # Product information
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_type = serializers.CharField(source='product.product_type', read_only=True)

    # School information
    school_name = serializers.CharField(source='school.name', read_only=True)

    # Display fields
    transaction_type_display = serializers.CharField(source='get_transaction_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    payment_method_display = serializers.CharField(source='get_payment_method_display', read_only=True)
    payment_gateway_display = serializers.CharField(source='get_payment_gateway_display', read_only=True)

    # Computed fields
    amount_formatted = serializers.SerializerMethodField()
    net_amount_formatted = serializers.SerializerMethodField()
    commission_total = serializers.SerializerMethodField()
    is_refundable = serializers.SerializerMethodField()
    days_since_transaction = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = [
            'id', 'transaction_number',
            'customer', 'customer_name', 'customer_email',
            'user',  'referred_by_agent',
            'product', 'product_name', 'product_type',
            'school', 'school_name',
            'transaction_type', 'transaction_type_display',
            'status', 'status_display',
            'currency', 'total_amount', 'amount_formatted',
            'net_amount', 'net_amount_formatted',
            'payment_method', 'payment_method_display',
            'payment_gateway', 'payment_gateway_display',
            'commission_total', 'is_refundable',
            'created_at', 'completed_at', 'days_since_transaction'
        ]
        read_only_fields = ['id', 'transaction_number', 'created_at']

    def get_referred_by_agent(self, obj):
        """Get basic agent info"""
        if obj.referred_by_agent:
            return {
                'id': str(obj.referred_by_agent.id),
                'agent_code': obj.referred_by_agent.agent_code,
                'full_name': obj.referred_by_agent.user.get_full_name() if obj.referred_by_agent.user else None
            }
        return None

    def get_amount_formatted(self, obj):
        """Format amount with currency symbol"""
        currency_symbols = {
            'USD': '$',
            'EUR': '€',
            'GBP': '£',
            'JPY': '¥',
        }
        symbol = currency_symbols.get(obj.currency, obj.currency)
        return f"{symbol}{obj.total_amount:.2f}"

    def get_net_amount_formatted(self, obj):
        """Format net amount with currency symbol"""
        currency_symbols = {
            'USD': '$',
            'EUR': '€',
            'GBP': '£',
            'JPY': '¥',
        }
        symbol = currency_symbols.get(obj.currency, obj.currency)
        return f"{symbol}{obj.net_amount:.2f}"

    def get_commission_total(self, obj):
        """Get total commissions generated from this transaction"""
        from apps.commissions.models import Commission
        total = Commission.objects.filter(transaction=obj).aggregate(
            total=Sum('commission_amount')
        )['total']
        return float(total) if total else 0.0

    def get_is_refundable(self, obj):
        """Check if transaction is refundable"""
        if obj.status != 'completed':
            return False

        # Check if transaction is within refund window (e.g., 30 days)
        if obj.completed_at:
            from django.utils import timezone
            from datetime import timedelta
            refund_window = timedelta(days=30)
            return timezone.now() - obj.completed_at <= refund_window

        return False

    def get_days_since_transaction(self, obj):
        """Calculate days since transaction was created"""
        from django.utils import timezone
        delta = timezone.now() - obj.created_at
        return delta.days


class TransactionDetailSerializer(serializers.ModelSerializer):
    """
    Comprehensive transaction detail serializer with nested relationships.
    Optimized with select_related and prefetch_related to minimize queries.
    Use this for detail endpoints where complete transaction information is needed.
    """

    # Customer information (nested)
    customer = serializers.SerializerMethodField()
    customer_name = serializers.CharField(source='customer.get_full_name', read_only=True)
    customer_email = serializers.EmailField(source='customer.email', read_only=True)
    customer_phone = serializers.CharField(source='customer.phone', read_only=True)

    # User information
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)

    # Agent information (nested)
    referred_by_agent = serializers.SerializerMethodField()

    # Product information (nested)
    product = serializers.SerializerMethodField()
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_type = serializers.CharField(source='product.product_type', read_only=True)

    # Subscription information
    subscription = serializers.SerializerMethodField()
    subscription_number = serializers.CharField(source='subscription.subscription_number', read_only=True)

    # School/Faculty information
    school = serializers.SerializerMethodField()
    school_name = serializers.CharField(source='school.name', read_only=True)
    faculty_name = serializers.CharField(source='faculty.name', read_only=True)
    department_name = serializers.CharField(source='department.name', read_only=True)

    # Geography
    country = serializers.SerializerMethodField()
    country_name = serializers.CharField(source='country.name', read_only=True)
    region_1_name = serializers.CharField(source='region_1.name', read_only=True)
    region_2_name = serializers.CharField(source='region_2.name', read_only=True)

    # Display fields
    transaction_type_display = serializers.CharField(source='get_transaction_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    payment_method_display = serializers.CharField(source='get_payment_method_display', read_only=True)
    payment_gateway_display = serializers.CharField(source='get_payment_gateway_display', read_only=True)

    # Commission rates
    commission_rates = serializers.SerializerMethodField()

    # Commissions (nested list)
    commissions = serializers.SerializerMethodField()

    # Payment gateway details (nested)
    stripe_payment = serializers.SerializerMethodField()
    paypal_payment = serializers.SerializerMethodField()

    # Computed fields
    amount_formatted = serializers.SerializerMethodField()
    net_amount_formatted = serializers.SerializerMethodField()
    tax_percentage = serializers.SerializerMethodField()
    discount_percentage = serializers.SerializerMethodField()
    commission_total = serializers.SerializerMethodField()
    commission_count = serializers.SerializerMethodField()
    is_refundable = serializers.SerializerMethodField()
    refund_window_days_remaining = serializers.SerializerMethodField()
    days_since_transaction = serializers.SerializerMethodField()
    processing_time_minutes = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = [
            # IDs
            'id', 'transaction_number',

            # Customer
            'customer', 'customer_name', 'customer_email', 'customer_phone',

            # User
            'user', 'user_name', 'user_email',

            # Product and subscription
            'product', 'product_name', 'product_type',
            'subscription', 'subscription_number',

            # Agent
            'referred_by_agent',

            # Location collected
            'location_collected', 'date_collected', 'collection_comment',

            # School/Faculty
            'school', 'school_name', 'faculty', 'faculty_name',
            'department', 'department_name',

            # Geography
            'country', 'country_name', 'region_1', 'region_1_name',
            'region_2', 'region_2_name',

            # Transaction details
            'transaction_type', 'transaction_type_display',
            'status', 'status_display',

            # Financial details
            'currency', 'subtotal', 'tax_amount', 'tax_percentage',
            'discount_amount', 'discount_percentage',
            'total_amount', 'amount_formatted',
            'net_amount', 'net_amount_formatted',

            # Payment details
            'payment_method', 'payment_method_display',
            'payment_gateway', 'payment_gateway_display',
            'gateway_transaction_id', 'gateway_fee',

            # Commission information
            'commission_rates', 'commission_config_source',
            'commission_config_snapshot', 'commissions',
            'commission_total', 'commission_count',

            # Invoice
            'invoice_number', 'invoice_url', 'invoice_sent_at',

            # QuickBooks integration
            'quickbooks_transaction_id', 'quickbooks_synced_at',
            'quickbooks_sync_status',

            # UTM and tracking
            'ip_address', 'user_agent', 'referrer_url',
            'utm_source', 'utm_medium', 'utm_campaign',

            # Payment gateway details
            'stripe_payment', 'paypal_payment',

            # Advance payment
            'advance_payment',

            # Refund information
            'is_refundable', 'refund_window_days_remaining',

            # Time tracking
            'days_since_transaction', 'processing_time_minutes',

            # Metadata and timestamps
            'metadata',
            'created_at', 'updated_at', 'completed_at'
        ]
        read_only_fields = [
            'id', 'transaction_number', 'created_at', 'updated_at',
            'commission_level_1_rate', 'commission_level_2_rate',
            'commission_level_3_rate', 'commission_level_4_rate',
            'commission_level_5_rate', 'commission_config_source',
            'commission_config_snapshot'
        ]

    def get_customer(self, obj):
        """Get customer basic information"""
        from apps.customers.serializers import CustomerBasicSerializer
        return CustomerBasicSerializer(obj.customer, context=self.context).data

    def get_referred_by_agent(self, obj):
        """Get agent information"""
        if obj.referred_by_agent:
            from apps.agents.serializers import AgentBasicSerializer
            return AgentBasicSerializer(obj.referred_by_agent, context=self.context).data
        return None

    def get_product(self, obj):
        """Get product information"""
        if obj.product:
            from apps.products.serializers import ProductBasicSerializer
            return ProductBasicSerializer(obj.product, context=self.context).data
        return None

    def get_subscription(self, obj):
        """Get subscription information"""
        if obj.subscription:
            from apps.subscriptions.serializers import SubscriptionBasicSerializer
            return SubscriptionBasicSerializer(obj.subscription, context=self.context).data
        return None

    def get_school(self, obj):
        """Get school information"""
        if obj.school:
            return {
                'id': str(obj.school.id),
                'name': obj.school.name,
                'code': obj.school.code
            }
        return None

    def get_country(self, obj):
        """Get country information"""
        if obj.country:
            return {
                'id': str(obj.country.id),
                'name': obj.country.name,
                'code': obj.country.code
            }
        return None

    def get_commission_rates(self, obj):
        """Get commission rates for this transaction"""
        return {
            'level_1': float(obj.commission_level_1_rate) if obj.commission_level_1_rate else 0.0,
            'level_2': float(obj.commission_level_2_rate) if obj.commission_level_2_rate else 0.0,
            'level_3': float(obj.commission_level_3_rate) if obj.commission_level_3_rate else 0.0,
            'level_4': float(obj.commission_level_4_rate) if obj.commission_level_4_rate else 0.0,
            'level_5': float(obj.commission_level_5_rate) if obj.commission_level_5_rate else 0.0,
            'source': obj.commission_config_source
        }

    def get_commissions(self, obj):
        """Get all commissions for this transaction"""
        from apps.commissions.models import Commission
        from apps.commissions.serializers import CommissionBasicSerializer

        commissions = Commission.objects.filter(transaction=obj).select_related(
            'agent', 'agent__user'
        )
        return CommissionBasicSerializer(commissions, many=True, context=self.context).data

    def get_stripe_payment(self, obj):
        """Get Stripe payment details if exists"""
        try:
            from apps.payments.models import StripePayment
            stripe_payment = StripePayment.objects.filter(transaction=obj).first()
            if stripe_payment:
                return {
                    'id': str(stripe_payment.id),
                    'stripe_payment_intent_id': stripe_payment.stripe_payment_intent_id,
                    'stripe_charge_id': stripe_payment.stripe_charge_id,
                    'status': stripe_payment.status,
                    'card_brand': stripe_payment.card_brand,
                    'card_last4': stripe_payment.card_last4,
                    'amount_refunded': float(stripe_payment.amount_refunded),
                    'receipt_url': stripe_payment.receipt_url,
                }
        except:
            pass
        return None

    def get_paypal_payment(self, obj):
        """Get PayPal payment details if exists"""
        try:
            from apps.payments.models import PayPalPayment
            paypal_payment = PayPalPayment.objects.filter(transaction=obj).first()
            if paypal_payment:
                return {
                    'id': str(paypal_payment.id),
                    'paypal_order_id': paypal_payment.paypal_order_id,
                    'paypal_capture_id': paypal_payment.paypal_capture_id,
                    'status': paypal_payment.status,
                    'payer_email': paypal_payment.payer_email,
                    'amount_refunded': float(paypal_payment.amount_refunded),
                }
        except:
            pass
        return None

    def get_amount_formatted(self, obj):
        """Format amount with currency symbol"""
        currency_symbols = {
            'USD': '$',
            'EUR': '€',
            'GBP': '£',
            'JPY': '¥',
        }
        symbol = currency_symbols.get(obj.currency, obj.currency)
        return f"{symbol}{obj.total_amount:.2f}"

    def get_net_amount_formatted(self, obj):
        """Format net amount with currency symbol"""
        currency_symbols = {
            'USD': '$',
            'EUR': '€',
            'GBP': '£',
            'JPY': '¥',
        }
        symbol = currency_symbols.get(obj.currency, obj.currency)
        return f"{symbol}{obj.net_amount:.2f}"

    def get_tax_percentage(self, obj):
        """Calculate tax percentage"""
        if obj.subtotal and obj.subtotal > 0:
            return float((obj.tax_amount / obj.subtotal) * 100)
        return 0.0

    def get_discount_percentage(self, obj):
        """Calculate discount percentage"""
        if obj.subtotal and obj.subtotal > 0:
            return float((obj.discount_amount / obj.subtotal) * 100)
        return 0.0

    def get_commission_total(self, obj):
        """Get total commissions generated from this transaction"""
        from apps.commissions.models import Commission
        total = Commission.objects.filter(transaction=obj).aggregate(
            total=Sum('commission_amount')
        )['total']
        return float(total) if total else 0.0

    def get_commission_count(self, obj):
        """Get number of commissions generated"""
        from apps.commissions.models import Commission
        return Commission.objects.filter(transaction=obj).count()

    def get_is_refundable(self, obj):
        """Check if transaction is refundable"""
        if obj.status != 'completed':
            return False

        # Check if transaction is within refund window (e.g., 30 days)
        if obj.completed_at:
            from django.utils import timezone
            from datetime import timedelta
            refund_window = timedelta(days=30)
            return timezone.now() - obj.completed_at <= refund_window

        return False

    def get_refund_window_days_remaining(self, obj):
        """Calculate days remaining in refund window"""
        if obj.status == 'completed' and obj.completed_at:
            from django.utils import timezone
            from datetime import timedelta
            refund_window = timedelta(days=30)
            expiry_date = obj.completed_at + refund_window
            remaining = expiry_date - timezone.now()
            return max(0, remaining.days)
        return 0

    def get_days_since_transaction(self, obj):
        """Calculate days since transaction was created"""
        from django.utils import timezone
        delta = timezone.now() - obj.created_at
        return delta.days

    def get_processing_time_minutes(self, obj):
        """Calculate transaction processing time in minutes"""
        if obj.completed_at:
            delta = obj.completed_at - obj.created_at
            return int(delta.total_seconds() / 60)
        return None


class TransactionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating transactions"""

    class Meta:
        model = Transaction
        fields = [
            'customer', 'user', 'subscription', 'product', 'school', 'faculty',
            'department', 'location_collected', 'date_collected', 'collection_comment',
            'transaction_type', 'status', 'currency', 'subtotal', 'tax_amount',
            'discount_amount', 'total_amount', 'net_amount', 'payment_method',
            'payment_gateway', 'gateway_transaction_id', 'gateway_fee',
            'invoice_number', 'referred_by_agent', 'ip_address', 'user_agent',
            'referrer_url', 'utm_source', 'utm_medium', 'utm_campaign',
            'country', 'region_1', 'region_2', 'advance_payment', 'metadata'
        ]

    def validate_subtotal(self, value):
        """Validate subtotal amount"""
        try:
            validate_currency_amount(value, min_amount=0, max_amount=1000000, decimal_places=2)
        except Exception as e:
            raise serializers.ValidationError(str(e))
        return value

    def validate_total_amount(self, value):
        """Validate total amount"""
        try:
            validate_currency_amount(value, min_amount=0, max_amount=1000000, decimal_places=2)
        except Exception as e:
            raise serializers.ValidationError(str(e))
        return value

    def validate_tax_amount(self, value):
        """Validate tax amount"""
        if value < 0:
            raise serializers.ValidationError('Tax amount cannot be negative.')
        try:
            validate_currency_amount(value, min_amount=0, max_amount=100000, decimal_places=2)
        except Exception as e:
            raise serializers.ValidationError(str(e))
        return value

    def validate_discount_amount(self, value):
        """Validate discount amount"""
        if value < 0:
            raise serializers.ValidationError('Discount amount cannot be negative.')
        try:
            validate_currency_amount(value, min_amount=0, max_amount=100000, decimal_places=2)
        except Exception as e:
            raise serializers.ValidationError(str(e))
        return value

    def validate_gateway_fee(self, value):
        """Validate gateway fee"""
        if value is not None:
            if value < 0:
                raise serializers.ValidationError('Gateway fee cannot be negative.')
            try:
                validate_currency_amount(value, min_amount=0, max_amount=10000, decimal_places=2)
            except Exception as e:
                raise serializers.ValidationError(str(e))
        return value

    def validate(self, attrs):
        """Validate transaction data"""
        # Ensure total_amount is positive
        total_amount = attrs.get('total_amount', 0)
        if total_amount <= 0:
            raise serializers.ValidationError({
                'total_amount': 'Transaction amount must be positive and less than $1,000,000. Received: ${:.2f}'.format(float(total_amount))
            })

        # Ensure net_amount is calculated correctly
        subtotal = Decimal(str(attrs.get('subtotal', 0)))
        tax = Decimal(str(attrs.get('tax_amount', 0)))
        discount = Decimal(str(attrs.get('discount_amount', 0)))

        # Calculate expected total
        expected_total = subtotal + tax - discount
        actual_total = Decimal(str(total_amount))

        if abs(actual_total - expected_total) > Decimal('0.01'):
            raise serializers.ValidationError({
                'total_amount': f'Total should be ${expected_total:.2f} (subtotal + tax - discount). Received: ${actual_total:.2f}'
            })

        # Validate discount doesn't exceed subtotal
        if discount > subtotal:
            raise serializers.ValidationError({
                'discount_amount': f'Discount amount (${discount:.2f}) cannot exceed subtotal (${subtotal:.2f}).'
            })

        return attrs

    def create(self, validated_data):
        """Create transaction and populate commission rates"""
        from django.utils.crypto import get_random_string

        # Generate unique transaction number
        while True:
            transaction_number = f"TXN-{get_random_string(12, '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ')}"
            if not Transaction.objects.filter(transaction_number=transaction_number).exists():
                break

        validated_data['transaction_number'] = transaction_number

        # Create transaction
        transaction = super().create(validated_data)

        # CRITICAL: Populate commission rates from config
        transaction.populate_commission_rates()
        transaction.save()

        return transaction


class TransactionUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating transactions"""

    class Meta:
        model = Transaction
        fields = [
            'status', 'payment_method', 'payment_gateway',
            'gateway_transaction_id', 'gateway_fee',
            'invoice_number', 'invoice_url', 'invoice_sent_at',
            'quickbooks_transaction_id', 'quickbooks_synced_at',
            'quickbooks_sync_status', 'metadata'
        ]

    def validate_status(self, value):
        """Prevent status changes after completion"""
        if self.instance and self.instance.status == 'completed':
            if value != 'completed' and value != 'refunded':
                raise serializers.ValidationError(
                    'Cannot change status of completed transaction except to refunded.'
                )
        return value


class CommissionCalculationSerializer(serializers.Serializer):
    """Serializer for commission calculation results"""

    transaction_id = serializers.UUIDField()
    commissions = serializers.ListField()
    total_commission_amount = serializers.DecimalField(max_digits=10, decimal_places=2)
