"""
Serializers for commissions app
Enhanced with comprehensive nested data and computed fields
"""

from rest_framework import serializers
from django.db.models import Sum, Count
from decimal import Decimal
from apps.core.validators import (
    validate_percentage,
    validate_currency_amount,
    validate_commission_rates_total
)
from .models import (
    CommissionConfigGlobal,
    CommissionConfigAgent,
    Commission,
    CommissionPayment
)


class CommissionConfigGlobalSerializer(serializers.ModelSerializer):
    """Serializer for global commission configuration"""

    created_by_email = serializers.EmailField(source='created_by.email', read_only=True)

    class Meta:
        model = CommissionConfigGlobal
        fields = [
            'id', 'level', 'commission_value', 'commission_type',
            'effective_from', 'effective_to', 'is_current',
            'notes', 'created_by', 'created_by_email',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_commission_value(self, value):
        """
        Validate commission rate is within acceptable range with precision check.
        Enhanced with detailed error messages for better UX.
        """
        commission_type = self.initial_data.get('commission_type', 'percentage')

        if commission_type == 'percentage':
            try:
                validate_percentage(value, min_value=0, max_value=100, decimal_places=4)
            except Exception as e:
                raise serializers.ValidationError(str(e))
        elif commission_type == 'fixed':
            try:
                validate_currency_amount(value, min_amount=0, max_amount=1000000, decimal_places=2)
            except Exception as e:
                raise serializers.ValidationError(str(e))

        return value

    def validate(self, attrs):
        """Cross-field validation"""
        # Check that effective_to is after effective_from
        effective_from = attrs.get('effective_from')
        effective_to = attrs.get('effective_to')

        if effective_from and effective_to and effective_to <= effective_from:
            raise serializers.ValidationError({
                'effective_to': 'Effective end date must be after effective start date.'
            })

        return attrs


class CommissionConfigAgentSerializer(serializers.ModelSerializer):
    """Serializer for agent-specific commission configuration"""

    agent_code = serializers.CharField(source='agent.agent_code', read_only=True)
    created_by_email = serializers.EmailField(source='created_by.email', read_only=True)

    class Meta:
        model = CommissionConfigAgent
        fields = [
            'id', 'agent', 'agent_code', 'level',
            'commission_value', 'commission_type',
            'effective_from', 'effective_to', 'is_current',
            'notes', 'created_by', 'created_by_email',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_commission_value(self, value):
        """
        Validate commission rate is within acceptable range with precision check.
        Enhanced with detailed error messages for better UX.
        """
        commission_type = self.initial_data.get('commission_type', 'percentage')

        if commission_type == 'percentage':
            try:
                validate_percentage(value, min_value=0, max_value=100, decimal_places=4)
            except Exception as e:
                raise serializers.ValidationError(str(e))
        elif commission_type == 'fixed':
            try:
                validate_currency_amount(value, min_amount=0, max_amount=1000000, decimal_places=2)
            except Exception as e:
                raise serializers.ValidationError(str(e))

        return value

    def validate(self, attrs):
        """Cross-field validation"""
        # Check that effective_to is after effective_from
        effective_from = attrs.get('effective_from')
        effective_to = attrs.get('effective_to')

        if effective_from and effective_to and effective_to <= effective_from:
            raise serializers.ValidationError({
                'effective_to': 'Effective end date must be after effective start date.'
            })

        return attrs


class CommissionBasicSerializer(serializers.ModelSerializer):
    """
    Basic commission serializer for nested references and quick lookups.
    Optimized for performance with minimal fields.
    """

    agent_code = serializers.CharField(source='agent.agent_code', read_only=True)
    agent_name = serializers.CharField(source='agent.user.get_full_name', read_only=True)
    level_display = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    amount_formatted = serializers.SerializerMethodField()

    class Meta:
        model = Commission
        fields = [
            'id', 'agent_code', 'agent_name',
            'level', 'level_display', 'commission_rate', 'commission_amount',
            'amount_formatted', 'currency', 'status', 'status_display'
        ]
        read_only_fields = ['id']

    def get_level_display(self, obj):
        """Format level display with rate"""
        return f"Level {obj.level} ({obj.commission_rate}%)"

    def get_amount_formatted(self, obj):
        """Format amount with currency symbol"""
        currency_symbols = {
            'USD': '$',
            'EUR': '€',
            'GBP': '£',
            'JPY': '¥',
        }
        symbol = currency_symbols.get(obj.currency, obj.currency)
        return f"{symbol}{obj.commission_amount:.2f}"


class CommissionListSerializer(serializers.ModelSerializer):
    """
    Serializer for commission list view with essential fields.
    Includes transaction and agent information for quick overview.
    """

    # Transaction information
    transaction_number = serializers.CharField(source='transaction.transaction_number', read_only=True)
    transaction_amount = serializers.DecimalField(
        source='transaction.total_amount',
        max_digits=10,
        decimal_places=2,
        read_only=True
    )

    # Agent information
    agent_code = serializers.CharField(source='agent.agent_code', read_only=True)
    agent_name = serializers.CharField(source='agent.user.get_full_name', read_only=True)
    agent_email = serializers.EmailField(source='agent.user.email', read_only=True)

    # Payment information
    payment_number = serializers.CharField(source='payment.payment_number', read_only=True)
    payment_status = serializers.CharField(source='payment.status', read_only=True)

    # Display fields
    level_display = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    # Computed fields
    amount_formatted = serializers.SerializerMethodField()
    days_pending = serializers.SerializerMethodField()
    is_payable = serializers.SerializerMethodField()

    class Meta:
        model = Commission
        fields = [
            'id', 'transaction', 'transaction_number', 'transaction_amount',
            'agent', 'agent_code', 'agent_name', 'agent_email',
            'level', 'level_display', 'commission_rate', 'commission_amount',
            'amount_formatted', 'currency',
            'status', 'status_display',
            'payment', 'payment_number', 'payment_status',
            'is_payable', 'days_pending',
            'paid_at', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def get_level_display(self, obj):
        """Format level display with rate"""
        return f"Level {obj.level} ({obj.commission_rate}%)"

    def get_amount_formatted(self, obj):
        """Format amount with currency symbol"""
        currency_symbols = {
            'USD': '$',
            'EUR': '€',
            'GBP': '£',
            'JPY': '¥',
        }
        symbol = currency_symbols.get(obj.currency, obj.currency)
        return f"{symbol}{obj.commission_amount:.2f}"

    def get_days_pending(self, obj):
        """Calculate days commission has been pending"""
        if obj.status in ['pending', 'approved']:
            from django.utils import timezone
            delta = timezone.now() - obj.created_at
            return delta.days
        return 0

    def get_is_payable(self, obj):
        """Check if commission is payable (approved and not paid)"""
        return obj.status == 'approved' and not obj.paid_at


class CommissionDetailSerializer(serializers.ModelSerializer):
    """
    Comprehensive commission detail serializer with nested relationships.
    Optimized with select_related and prefetch_related to minimize queries.
    Use this for detail endpoints where complete commission information is needed.
    """

    # Transaction information (nested)
    transaction = serializers.SerializerMethodField()
    transaction_number = serializers.CharField(source='transaction.transaction_number', read_only=True)
    transaction_total = serializers.DecimalField(
        source='transaction.total_amount',
        max_digits=10,
        decimal_places=2,
        read_only=True
    )
    transaction_date = serializers.DateTimeField(source='transaction.created_at', read_only=True)
    customer_name = serializers.CharField(source='transaction.customer.get_full_name', read_only=True)

    # Agent information (nested)
    agent = serializers.SerializerMethodField()
    agent_code = serializers.CharField(source='agent.agent_code', read_only=True)
    agent_name = serializers.CharField(source='agent.user.get_full_name', read_only=True)
    agent_email = serializers.EmailField(source='agent.user.email', read_only=True)
    agent_tier = serializers.CharField(source='agent.tier_level', read_only=True)

    # Payment information (nested)
    payment = serializers.SerializerMethodField()
    payment_number = serializers.CharField(source='payment.payment_number', read_only=True)
    payment_status = serializers.CharField(source='payment.status', read_only=True)
    payment_method = serializers.CharField(source='payment.payment_method', read_only=True)

    # Commission rate information (nested)
    rate = serializers.SerializerMethodField()

    # Approval information
    approved_by_name = serializers.CharField(source='approved_by.get_full_name', read_only=True)
    approved_by_email = serializers.EmailField(source='approved_by.email', read_only=True)

    # Display fields
    level_display = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    # Computed fields
    amount_formatted = serializers.SerializerMethodField()
    days_pending = serializers.SerializerMethodField()
    days_since_approved = serializers.SerializerMethodField()
    is_payable = serializers.SerializerMethodField()
    payment_eligibility_date = serializers.SerializerMethodField()
    commission_percentage_of_transaction = serializers.SerializerMethodField()

    class Meta:
        model = Commission
        fields = [
            # IDs
            'id',

            # Transaction
            'transaction', 'transaction_number', 'transaction_total',
            'transaction_date', 'customer_name',

            # Agent
            'agent', 'agent_code', 'agent_name', 'agent_email', 'agent_tier',

            # Commission details
            'level', 'level_display', 'commission_rate', 'commission_amount',
            'amount_formatted', 'currency',
            'commission_percentage_of_transaction',

            # Status
            'status', 'status_display',

            # Rate configuration
            'rate',

            # Payment
            'payment', 'payment_number', 'payment_status', 'payment_method',
            'paid_at',

            # Approval
            'approved_by', 'approved_by_name', 'approved_by_email', 'approved_at',

            # Eligibility
            'is_payable', 'payment_eligibility_date',
            'days_pending', 'days_since_approved',

            # Metadata
            'notes', 'metadata',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'transaction', 'agent', 'level', 'commission_rate',
            'commission_amount', 'currency', 'payment', 'paid_at',
            'approved_by', 'approved_at', 'created_at', 'updated_at'
        ]

    def get_transaction(self, obj):
        """Get transaction basic information"""
        from apps.transactions.serializers import TransactionBasicSerializer
        return TransactionBasicSerializer(obj.transaction, context=self.context).data

    def get_agent(self, obj):
        """Get agent basic information"""
        from apps.agents.serializers import AgentBasicSerializer
        return AgentBasicSerializer(obj.agent, context=self.context).data

    def get_payment(self, obj):
        """Get payment information if exists"""
        if obj.payment:
            return {
                'id': str(obj.payment.id),
                'payment_number': obj.payment.payment_number,
                'total_amount': float(obj.payment.total_amount),
                'status': obj.payment.status,
                'payment_method': obj.payment.payment_method,
                'processed_at': obj.payment.processed_at,
                'completed_at': obj.payment.completed_at
            }
        return None

    def get_rate(self, obj):
        """Get commission rate configuration details"""
        # Try to find the rate config that was used
        try:
            config = CommissionConfigAgent.objects.filter(
                agent=obj.agent,
                level=obj.level,
                is_current=True
            ).first()

            if not config:
                config = CommissionConfigGlobal.objects.filter(
                    level=obj.level,
                    is_current=True
                ).first()

            if config:
                return {
                    'type': 'agent' if isinstance(config, CommissionConfigAgent) else 'global',
                    'level': config.level,
                    'commission_value': float(config.commission_value),
                    'commission_type': config.commission_type,
                    'effective_from': config.effective_from,
                    'effective_to': config.effective_to
                }
        except:
            pass

        return {
            'type': 'unknown',
            'level': obj.level,
            'commission_value': float(obj.commission_rate),
            'commission_type': 'percentage'
        }

    def get_level_display(self, obj):
        """Format level display with rate"""
        return f"Level {obj.level} ({obj.commission_rate}%)"

    def get_amount_formatted(self, obj):
        """Format amount with currency symbol"""
        currency_symbols = {
            'USD': '$',
            'EUR': '€',
            'GBP': '£',
            'JPY': '¥',
        }
        symbol = currency_symbols.get(obj.currency, obj.currency)
        return f"{symbol}{obj.commission_amount:.2f}"

    def get_days_pending(self, obj):
        """Calculate days commission has been pending"""
        if obj.status in ['pending', 'approved'] and not obj.paid_at:
            from django.utils import timezone
            delta = timezone.now() - obj.created_at
            return delta.days
        return 0

    def get_days_since_approved(self, obj):
        """Calculate days since commission was approved"""
        if obj.approved_at:
            from django.utils import timezone
            delta = timezone.now() - obj.approved_at
            return delta.days
        return None

    def get_is_payable(self, obj):
        """Check if commission is payable (approved and not paid)"""
        return obj.status == 'approved' and not obj.paid_at

    def get_payment_eligibility_date(self, obj):
        """Calculate when commission becomes eligible for payment (e.g., 30 days after creation)"""
        if obj.status == 'approved' and not obj.paid_at:
            from datetime import timedelta
            # Assume 30-day waiting period for payment eligibility
            return obj.created_at + timedelta(days=30)
        return None

    def get_commission_percentage_of_transaction(self, obj):
        """Calculate commission as percentage of transaction total"""
        if obj.transaction and obj.transaction.total_amount > 0:
            return float((obj.commission_amount / obj.transaction.total_amount) * 100)
        return 0.0


class CommissionPaymentListSerializer(serializers.ModelSerializer):
    """Serializer for commission payment list view"""

    agent_code = serializers.CharField(source='agent.agent_code', read_only=True)
    agent_name = serializers.CharField(source='agent.user.get_full_name', read_only=True)
    processed_by_email = serializers.EmailField(source='processed_by.email', read_only=True)
    commission_count = serializers.SerializerMethodField()

    class Meta:
        model = CommissionPayment
        fields = [
            'id', 'agent', 'agent_code', 'agent_name',
            'payment_number', 'total_amount', 'currency',
            'payment_method', 'payment_gateway', 'status',
            'processed_by', 'processed_by_email',
            'processed_at', 'completed_at',
            'commission_count', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def get_commission_count(self, obj):
        """Get number of commissions in this payment"""
        return obj.commissions.count()


class CommissionPaymentDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for commission payment detail view
    SECURITY: Bank account number is masked in responses
    """

    agent_code = serializers.CharField(source='agent.agent_code', read_only=True)
    agent_name = serializers.CharField(source='agent.user.get_full_name', read_only=True)
    agent_email = serializers.EmailField(source='agent.user.email', read_only=True)
    processed_by_email = serializers.EmailField(source='processed_by.email', read_only=True)

    # Include commissions in this payment
    commissions = CommissionListSerializer(many=True, read_only=True)

    # Masked bank account number
    bank_account_number_masked = serializers.SerializerMethodField()

    class Meta:
        model = CommissionPayment
        fields = [
            'id', 'agent', 'agent_code', 'agent_name', 'agent_email',
            'payment_number', 'total_amount', 'currency',
            'payment_method', 'payment_gateway',
            'gateway_transaction_id', 'bank_account_number_masked',
            'bank_name', 'bank_code', 'status',
            'processed_by', 'processed_by_email',
            'processed_at', 'completed_at',
            'notes', 'metadata', 'created_at', 'updated_at',
            'commissions'
        ]
        read_only_fields = [
            'id', 'processed_by', 'processed_at',
            'completed_at', 'created_at', 'updated_at'
        ]
        extra_kwargs = {
            'bank_account_number': {'write_only': True}
        }

    def get_bank_account_number_masked(self, obj):
        """Mask bank account number except last 4 digits"""
        if not obj.bank_account_number:
            return None

        account = str(obj.bank_account_number)
        if len(account) <= 4:
            return '****'

        return '*' * (len(account) - 4) + account[-4:]


class CommissionPaymentCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating commission payments"""

    commission_ids = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True,
        help_text='List of commission IDs to include in this payment'
    )

    class Meta:
        model = CommissionPayment
        fields = [
            'agent', 'currency', 'payment_method',
            'payment_gateway', 'bank_account_number',
            'bank_name', 'bank_code', 'notes', 'commission_ids'
        ]

    def validate_commission_ids(self, value):
        """Validate that commissions exist and are eligible for payment"""
        if not value:
            raise serializers.ValidationError('At least one commission must be included.')

        commissions = Commission.objects.filter(id__in=value, status='approved')
        if commissions.count() != len(value):
            raise serializers.ValidationError('Some commissions are invalid or not approved.')

        # Check all commissions belong to the same agent
        agents = commissions.values_list('agent_id', flat=True).distinct()
        if len(agents) > 1:
            raise serializers.ValidationError('All commissions must belong to the same agent.')

        return value

    def validate(self, attrs):
        """Cross-field validation"""
        commission_ids = attrs.get('commission_ids', [])
        agent = attrs.get('agent')

        # Verify commissions belong to the specified agent
        if commission_ids and agent:
            commissions = Commission.objects.filter(id__in=commission_ids, agent=agent)
            if commissions.count() != len(commission_ids):
                raise serializers.ValidationError({
                    'commission_ids': 'All commissions must belong to the specified agent.'
                })

        return attrs

    def create(self, validated_data):
        """Create payment and link commissions"""
        from django.utils.crypto import get_random_string
        from decimal import Decimal

        commission_ids = validated_data.pop('commission_ids')

        # Generate unique payment number
        while True:
            payment_number = f"PAY-{get_random_string(12, '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ')}"
            if not CommissionPayment.objects.filter(payment_number=payment_number).exists():
                break

        # Calculate total amount from commissions
        commissions = Commission.objects.filter(id__in=commission_ids)
        total_amount = sum(c.commission_amount for c in commissions)

        validated_data['payment_number'] = payment_number
        validated_data['total_amount'] = total_amount

        # Create payment
        payment = super().create(validated_data)

        # Update commissions to link to this payment
        commissions.update(payment=payment)

        return payment


class CommissionEarningsSerializer(serializers.Serializer):
    """Serializer for agent commission earnings summary"""

    agent_id = serializers.UUIDField()
    total_earned = serializers.DecimalField(max_digits=10, decimal_places=2)
    total_paid = serializers.DecimalField(max_digits=10, decimal_places=2)
    total_pending = serializers.DecimalField(max_digits=10, decimal_places=2)
    balance = serializers.DecimalField(max_digits=10, decimal_places=2)
    by_status = serializers.DictField()
    by_level = serializers.DictField()
