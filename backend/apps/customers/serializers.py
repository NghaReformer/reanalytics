"""
Serializers for customers app
Enhanced with comprehensive nested data and computed fields
"""

from rest_framework import serializers
from django.db.models import Sum, Count, Q
from .models import Customer, CustomerLocation, CustomerSatisfaction


class CustomerLocationSerializer(serializers.ModelSerializer):
    """Serializer for customer locations"""

    location_type_display = serializers.CharField(source='get_location_type_display', read_only=True)

    class Meta:
        model = CustomerLocation
        fields = [
            'id', 'customer', 'location_type', 'location_type_display',
            'country_code', 'country_name', 'state_province', 'city',
            'postal_code', 'address_line1', 'address_line2',
            'latitude', 'longitude', 'timezone', 'is_primary',
            'detected_from_ip', 'detected_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'detected_at', 'created_at', 'updated_at']


class CustomerSatisfactionSerializer(serializers.ModelSerializer):
    """Serializer for customer satisfaction"""

    satisfaction_level_display = serializers.CharField(source='get_satisfaction_level_display', read_only=True)
    feedback_category_display = serializers.CharField(source='get_feedback_category_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    responded_by_name = serializers.CharField(source='responded_by.get_full_name', read_only=True)
    responded_by_email = serializers.EmailField(source='responded_by.email', read_only=True)

    class Meta:
        model = CustomerSatisfaction
        fields = [
            'id', 'customer', 'transaction',
            'satisfaction_level', 'satisfaction_level_display',
            'service_quality', 'value_for_money', 'would_recommend',
            'feedback_text', 'feedback_category', 'feedback_category_display',
            'responded_by', 'responded_by_name', 'responded_by_email',
            'responded_at', 'response_text',
            'status', 'status_display', 'created_at'
        ]
        read_only_fields = [
            'id', 'responded_by', 'responded_at', 'created_at'
        ]


class CustomerBasicSerializer(serializers.ModelSerializer):
    """
    Basic customer serializer for nested references and quick lookups.
    Optimized for performance with minimal fields.
    """

    full_name = serializers.CharField(source='get_full_name', read_only=True)
    status_display = serializers.CharField(source='get_payment_status_display', read_only=True)

    class Meta:
        model = Customer
        fields = [
            'id', 'customer_number', 'full_name', 'email', 'phone',
            'customer_type', 'payment_status', 'status_display',
            'is_active'
        ]
        read_only_fields = ['id', 'customer_number']


class CustomerListSerializer(serializers.ModelSerializer):
    """
    Serializer for customer list view with essential fields.
    Includes basic statistics for quick overview.
    """

    full_name = serializers.CharField(source='get_full_name', read_only=True)
    referred_by_agent = serializers.SerializerMethodField()
    school_name = serializers.SerializerMethodField()
    country_name = serializers.SerializerMethodField()

    # Display fields
    customer_type_display = serializers.CharField(source='get_customer_type_display', read_only=True)
    payment_status_display = serializers.CharField(source='get_payment_status_display', read_only=True)
    gender_display = serializers.CharField(source='get_gender_display', read_only=True)

    # Quick statistics
    total_transactions = serializers.SerializerMethodField()
    active_subscriptions = serializers.SerializerMethodField()

    # Computed fields
    days_since_last_purchase = serializers.SerializerMethodField()

    class Meta:
        model = Customer
        fields = [
            'id', 'customer_number', 'full_name', 'email', 'phone',
            'customer_type', 'customer_type_display',
            'payment_status', 'payment_status_display',
            'gender', 'gender_display',
            'school_name', 'referred_by_agent', 'country_name',
            'total_lifetime_value', 'outstanding_balance',
            'total_transactions', 'active_subscriptions',
            'is_active', 'created_at', 'last_purchase_at',
            'days_since_last_purchase',
            'agent_application_status', 'wants_to_become_agent'
        ]
        read_only_fields = ['id', 'customer_number', 'created_at']

    def get_school_name(self, obj):
        """Get school name"""
        return obj.school.name if obj.school else None

    def get_country_name(self, obj):
        """Get country name"""
        return obj.country.name if obj.country else None

    def get_referred_by_agent(self, obj):
        """Get basic agent info who referred this customer"""
        if obj.referred_by_agent:
            return {
                'id': str(obj.referred_by_agent.id),
                'agent_code': obj.referred_by_agent.agent_code,
                'full_name': obj.referred_by_agent.user.get_full_name() if obj.referred_by_agent.user else None
            }
        return None

    def get_total_transactions(self, obj):
        """Get total number of transactions"""
        return obj.transactions.count()

    def get_active_subscriptions(self, obj):
        """Get number of active subscriptions"""
        return obj.subscriptions.filter(status='active').count()

    def get_days_since_last_purchase(self, obj):
        """Calculate days since last purchase"""
        if obj.last_purchase_at:
            from django.utils import timezone
            delta = timezone.now() - obj.last_purchase_at
            return delta.days
        return None


class CustomerDetailSerializer(serializers.ModelSerializer):
    """
    Comprehensive customer detail serializer with nested relationships and statistics.
    Optimized with select_related and prefetch_related to minimize queries.
    Use this for detail endpoints where complete customer information is needed.
    """

    # Basic information
    full_name = serializers.CharField(source='get_full_name', read_only=True)

    # User information (if linked)
    user_id = serializers.UUIDField(source='user.id', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)
    user_is_active = serializers.BooleanField(source='user.is_active', read_only=True)
    user_last_login = serializers.DateTimeField(source='user.last_login', read_only=True)

    # Nested agents
    referred_by_agent = serializers.SerializerMethodField()
    parent_agent = serializers.SerializerMethodField()
    converted_to_agent = serializers.SerializerMethodField()

    # Nested locations
    school = serializers.SerializerMethodField()
    faculty_name = serializers.SerializerMethodField()
    specialization_name = serializers.SerializerMethodField()

    # Geography
    country = serializers.SerializerMethodField()
    country_name = serializers.SerializerMethodField()
    region_1_name = serializers.SerializerMethodField()
    region_2_name = serializers.SerializerMethodField()

    # Display fields
    customer_type_display = serializers.CharField(source='get_customer_type_display', read_only=True)
    customer_segment_display = serializers.CharField(source='get_customer_segment_display', read_only=True)
    payment_status_display = serializers.CharField(source='get_payment_status_display', read_only=True)
    gender_display = serializers.CharField(source='get_gender_display', read_only=True)
    agent_application_status_display = serializers.CharField(source='get_agent_application_status_display', read_only=True)

    # Include related data
    locations = CustomerLocationSerializer(many=True, read_only=True)
    satisfaction_records = CustomerSatisfactionSerializer(many=True, read_only=True)

    # Statistics and computed fields
    total_spent = serializers.SerializerMethodField()
    total_transactions = serializers.SerializerMethodField()
    completed_transactions = serializers.SerializerMethodField()
    failed_transactions = serializers.SerializerMethodField()
    active_subscriptions_count = serializers.SerializerMethodField()
    expired_subscriptions_count = serializers.SerializerMethodField()
    lifetime_value = serializers.SerializerMethodField()
    average_transaction_value = serializers.SerializerMethodField()
    days_since_last_purchase = serializers.SerializerMethodField()
    days_as_customer = serializers.SerializerMethodField()
    purchase_frequency = serializers.SerializerMethodField()
    satisfaction_score = serializers.SerializerMethodField()
    risk_level = serializers.SerializerMethodField()

    class Meta:
        model = Customer
        fields = [
            # IDs
            'id', 'customer_number', 'user_id',

            # Basic information
            'full_name', 'first_name', 'last_name', 'email', 'phone',
            'date_of_birth', 'gender', 'gender_display',

            # User connection
            'user', 'user_email', 'user_is_active', 'user_last_login',

            # Customer classification
            'customer_type', 'customer_type_display',
            'customer_segment', 'customer_segment_display',
            'payment_status', 'payment_status_display',

            # Geographic information
            'country', 'country_name', 'region_1', 'region_1_name',
            'region_2', 'region_2_name', 'city', 'address', 'postal_code',

            # Education information
            'school', 'faculty', 'faculty_name',
            'specialization', 'specialization_name',
            'student_id', 'enrollment_year', 'graduation_year',

            # Agent relationships
            'referred_by_agent', 'parent_agent',

            # Agent conversion
            'wants_to_become_agent', 'agent_application_status',
            'agent_application_status_display', 'agent_application_date',
            'converted_to_agent',

            # Financial information
            'total_lifetime_value', 'outstanding_balance', 'credit_limit',
            'total_spent', 'average_transaction_value',

            # Statistics
            'total_transactions', 'completed_transactions', 'failed_transactions',
            'active_subscriptions_count', 'expired_subscriptions_count',
            'lifetime_value', 'purchase_frequency', 'satisfaction_score',
            'days_since_last_purchase', 'days_as_customer', 'risk_level',

            # Related data
            'locations', 'satisfaction_records',

            # Status and metadata
            'is_active', 'notes', 'metadata',
            'created_at', 'updated_at', 'last_purchase_at'
        ]
        read_only_fields = [
            'id', 'customer_number', 'created_at', 'updated_at',
            'last_purchase_at', 'converted_to_agent',
            'agent_application_date', 'total_lifetime_value',
            'outstanding_balance'
        ]

    def get_referred_by_agent(self, obj):
        """Get detailed agent info who referred this customer"""
        if obj.referred_by_agent:
            from apps.agents.serializers import AgentBasicSerializer
            return AgentBasicSerializer(obj.referred_by_agent, context=self.context).data
        return None

    def get_parent_agent(self, obj):
        """Get parent agent info"""
        if obj.parent_agent:
            from apps.agents.serializers import AgentBasicSerializer
            return AgentBasicSerializer(obj.parent_agent, context=self.context).data
        return None

    def get_converted_to_agent(self, obj):
        """Get agent info if customer converted"""
        if obj.converted_to_agent:
            from apps.agents.serializers import AgentBasicSerializer
            return AgentBasicSerializer(obj.converted_to_agent, context=self.context).data
        return None

    def get_school(self, obj):
        """Get school information"""
        if obj.school:
            return {
                'id': str(obj.school.id),
                'name': obj.school.name,
                'code': obj.school.code,
                'country': obj.school.country.name if obj.school.country else None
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

    def get_country_name(self, obj):
        """Get country name"""
        return obj.country.name if obj.country else None

    def get_faculty_name(self, obj):
        """Get faculty name"""
        return obj.faculty.name if obj.faculty else None

    def get_specialization_name(self, obj):
        """Get specialization name"""
        return obj.specialization.name if obj.specialization else None

    def get_region_1_name(self, obj):
        """Get region 1 name"""
        return obj.region_1.name if obj.region_1 else None

    def get_region_2_name(self, obj):
        """Get region 2 name"""
        return obj.region_2.name if obj.region_2 else None

    def get_total_spent(self, obj):
        """Calculate total amount spent (completed transactions only)"""
        total = obj.transactions.filter(
            status='completed'
        ).aggregate(total=Sum('total_amount'))['total']
        return float(total) if total else 0.0

    def get_total_transactions(self, obj):
        """Get total number of transactions"""
        return obj.transactions.count()

    def get_completed_transactions(self, obj):
        """Get number of completed transactions"""
        return obj.transactions.filter(status='completed').count()

    def get_failed_transactions(self, obj):
        """Get number of failed transactions"""
        return obj.transactions.filter(status='failed').count()

    def get_active_subscriptions_count(self, obj):
        """Get number of active subscriptions"""
        return obj.subscriptions.filter(status='active').count()

    def get_expired_subscriptions_count(self, obj):
        """Get number of expired subscriptions"""
        return obj.subscriptions.filter(status='expired').count()

    def get_lifetime_value(self, obj):
        """Calculate customer lifetime value"""
        return float(obj.total_lifetime_value)

    def get_average_transaction_value(self, obj):
        """Calculate average transaction value"""
        completed = obj.transactions.filter(status='completed')
        count = completed.count()
        if count == 0:
            return 0.0
        total = completed.aggregate(total=Sum('total_amount'))['total']
        return float(total / count) if total else 0.0

    def get_days_since_last_purchase(self, obj):
        """Calculate days since last purchase"""
        if obj.last_purchase_at:
            from django.utils import timezone
            delta = timezone.now() - obj.last_purchase_at
            return delta.days
        return None

    def get_days_as_customer(self, obj):
        """Calculate days since customer registration"""
        from django.utils import timezone
        delta = timezone.now() - obj.created_at
        return delta.days

    def get_purchase_frequency(self, obj):
        """Calculate purchase frequency (purchases per month)"""
        days = self.get_days_as_customer(obj)
        if days == 0:
            return 0.0
        completed = obj.transactions.filter(status='completed').count()
        return (completed / days) * 30  # Normalize to per month

    def get_satisfaction_score(self, obj):
        """Calculate average satisfaction score"""
        from django.db.models import Avg
        avg_score = obj.satisfaction_records.aggregate(
            avg=Avg('satisfaction_level')
        )['avg']
        return float(avg_score) if avg_score else None

    def get_risk_level(self, obj):
        """
        Calculate customer risk level based on:
        - Outstanding balance
        - Failed transactions
        - Days since last purchase
        """
        risk_score = 0

        # Outstanding balance risk
        if obj.outstanding_balance > 0:
            risk_score += min(int(float(obj.outstanding_balance) / 100), 3)

        # Failed transaction risk
        failed = self.get_failed_transactions(obj)
        if failed > 5:
            risk_score += 3
        elif failed > 2:
            risk_score += 2
        elif failed > 0:
            risk_score += 1

        # Inactivity risk
        days_since = self.get_days_since_last_purchase(obj)
        if days_since:
            if days_since > 180:
                risk_score += 3
            elif days_since > 90:
                risk_score += 2
            elif days_since > 30:
                risk_score += 1

        # Return risk level
        if risk_score >= 7:
            return 'high'
        elif risk_score >= 4:
            return 'medium'
        return 'low'


class CustomerCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating customers"""

    class Meta:
        model = Customer
        fields = [
            'id', 'customer_number', 'user', 'first_name', 'last_name', 'email', 'phone',
            'date_of_birth', 'gender', 'country', 'region_1', 'region_2',
            'city', 'address', 'postal_code', 'school', 'faculty',
            'specialization', 'student_id', 'enrollment_year',
            'graduation_year', 'referred_by_agent', 'customer_type',
            'customer_segment', 'notes', 'metadata'
        ]
        read_only_fields = ['id', 'customer_number']

    def create(self, validated_data):
        """Generate customer number and create customer"""
        from django.utils.crypto import get_random_string

        # Generate unique customer number
        while True:
            customer_number = f"CUST-{get_random_string(10, '0123456789')}"
            if not Customer.objects.filter(customer_number=customer_number).exists():
                break

        validated_data['customer_number'] = customer_number
        return super().create(validated_data)


class CustomerUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating customers"""

    class Meta:
        model = Customer
        fields = [
            'first_name', 'last_name', 'email', 'phone',
            'date_of_birth', 'gender', 'country', 'region_1', 'region_2',
            'city', 'address', 'postal_code', 'school', 'faculty',
            'specialization', 'student_id', 'enrollment_year',
            'graduation_year', 'customer_type', 'customer_segment',
            'payment_status', 'credit_limit', 'is_active', 'notes', 'metadata'
        ]


class CustomerAgentApplicationSerializer(serializers.Serializer):
    """Serializer for customer agent application"""

    notes = serializers.CharField(required=False, allow_blank=True)


class CustomerAgentConversionSerializer(serializers.Serializer):
    """Serializer for converting customer to agent"""

    agent_code = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text='Custom agent code (auto-generated if not provided)'
    )
