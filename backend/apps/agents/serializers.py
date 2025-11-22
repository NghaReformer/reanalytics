"""
Serializers for agents app
Enhanced with comprehensive nested data and computed fields
"""

from rest_framework import serializers
from django.db.models import Sum, Q
from .models import Agent, AgentRelationship
from apps.core.encryption import mask_sensitive_data


class AgentRelationshipSerializer(serializers.ModelSerializer):
    """Serializer for agent relationships"""

    agent_code = serializers.CharField(source='agent.agent_code', read_only=True)
    parent_agent_code = serializers.CharField(source='parent_agent.agent_code', read_only=True)
    agent_name = serializers.CharField(source='agent.user.get_full_name', read_only=True)
    parent_agent_name = serializers.CharField(source='parent_agent.user.get_full_name', read_only=True)

    class Meta:
        model = AgentRelationship
        fields = [
            'id', 'agent', 'agent_code', 'agent_name',
            'parent_agent', 'parent_agent_code', 'parent_agent_name',
            'level', 'established_at'
        ]
        read_only_fields = ['id', 'established_at']


class AgentBasicSerializer(serializers.ModelSerializer):
    """
    Basic agent serializer for nested references and list views.
    Optimized for performance with minimal fields.
    """

    full_name = serializers.CharField(source='user.get_full_name', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)
    referral_url = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Agent
        fields = [
            'id', 'agent_code', 'full_name', 'email',
            'status', 'status_display', 'tier_level',
            'verification_status', 'referral_url'
        ]
        read_only_fields = ['id', 'agent_code']

    def get_referral_url(self, obj):
        """Generate full referral URL"""
        request = self.context.get('request')
        if request and obj.referral_link_slug:
            return f"{request.build_absolute_uri('/')[:-1]}/join/{obj.referral_link_slug}"
        return None


class AgentListSerializer(serializers.ModelSerializer):
    """
    Serializer for agent list view with essential fields.
    Use this for list endpoints to maintain good performance.
    """

    full_name = serializers.CharField(source='user.get_full_name', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)
    phone = serializers.CharField(source='user.phone', read_only=True)
    parent_agent_name = serializers.SerializerMethodField()
    verified_by_email = serializers.EmailField(source='verified_by.email', read_only=True)
    verification_status_display = serializers.CharField(source='get_verification_status_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    downline_count = serializers.SerializerMethodField()
    total_customers = serializers.SerializerMethodField()
    referral_url = serializers.SerializerMethodField()

    class Meta:
        model = Agent
        fields = [
            'id', 'agent_code', 'full_name', 'email', 'phone',
            'status', 'status_display', 'verification_status', 'verification_status_display',
            'tier_level', 'referral_link_slug', 'referral_url',
            'parent_agent_name', 'downline_count', 'total_customers',
            'verified_at', 'verified_by_email', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'agent_code', 'created_at', 'updated_at']

    def get_parent_agent_name(self, obj):
        """Get parent agent name"""
        parent_rel = obj.parent_relationships.select_related('parent_agent__user').first()
        if parent_rel and parent_rel.parent_agent:
            return parent_rel.parent_agent.user.get_full_name()
        return None

    def get_downline_count(self, obj):
        """Get total number of agents in downline"""
        return obj.child_relationships.count()

    def get_total_customers(self, obj):
        """Get total number of customers referred by this agent"""
        return obj.referred_customers.count()

    def get_referral_url(self, obj):
        """Generate full referral URL"""
        request = self.context.get('request')
        if request and obj.referral_link_slug:
            return f"{request.build_absolute_uri('/')[:-1]}/join/{obj.referral_link_slug}"
        return None


class AgentDetailSerializer(serializers.ModelSerializer):
    """
    Comprehensive agent detail serializer with nested relationships and statistics.
    Optimized with select_related and prefetch_related to minimize queries.
    Use this for detail endpoints where complete agent information is needed.
    """

    # User information (nested)
    user_id = serializers.UUIDField(source='user.id', read_only=True)
    full_name = serializers.CharField(source='user.get_full_name', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)
    phone = serializers.CharField(source='user.phone', read_only=True)
    avatar_url = serializers.URLField(source='user.avatar_url', read_only=True)
    is_verified = serializers.BooleanField(source='user.is_verified', read_only=True)
    last_login = serializers.DateTimeField(source='user.last_login', read_only=True)

    # Parent agent (nested with basic info)
    parent_agent = serializers.SerializerMethodField()

    # Display fields
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    verification_status_display = serializers.CharField(source='get_verification_status_display', read_only=True)
    tier_level_display = serializers.CharField(source='get_tier_level_display', read_only=True)
    payment_method_display = serializers.CharField(source='get_payment_method_display', read_only=True)

    # Verification/Approval information
    verified_by_name = serializers.CharField(source='verified_by.get_full_name', read_only=True)
    verified_by_email = serializers.EmailField(source='verified_by.email', read_only=True)
    approved_by_name = serializers.CharField(source='approved_by.get_full_name', read_only=True)
    approved_by_email = serializers.EmailField(source='approved_by.email', read_only=True)

    # Computed URLs and links
    referral_url = serializers.SerializerMethodField()
    dashboard_url = serializers.SerializerMethodField()

    # Related data (nested for comprehensive view)
    parent_relationships = AgentRelationshipSerializer(many=True, read_only=True)
    child_relationships = AgentRelationshipSerializer(many=True, read_only=True)

    # Masked sensitive fields (SECURITY: Never expose raw encrypted data in responses)
    payment_email_masked = serializers.SerializerMethodField()
    paypal_email_masked = serializers.SerializerMethodField()
    tax_id_masked = serializers.SerializerMethodField()

    # Statistics and aggregations
    downline_count = serializers.SerializerMethodField()
    total_customers = serializers.SerializerMethodField()
    active_customers = serializers.SerializerMethodField()
    total_transactions = serializers.SerializerMethodField()
    total_revenue_generated = serializers.SerializerMethodField()
    total_commissions_earned = serializers.SerializerMethodField()
    total_commissions_paid = serializers.SerializerMethodField()
    total_commissions_pending = serializers.SerializerMethodField()
    commission_balance = serializers.SerializerMethodField()
    commissions_by_level = serializers.SerializerMethodField()
    avg_commission_rate = serializers.SerializerMethodField()
    conversion_rate = serializers.SerializerMethodField()

    class Meta:
        model = Agent
        fields = [
            # IDs
            'id', 'agent_code', 'user_id',

            # User information
            'full_name', 'email', 'phone', 'avatar_url', 'is_verified', 'last_login',

            # Agent details
            'status', 'status_display', 'tier_level', 'tier_level_display',
            'referral_link_slug', 'referral_url', 'dashboard_url',

            # Payment information (masked for security)
            'payment_method', 'payment_method_display',
            'payment_email_masked', 'paypal_email_masked', 'tax_id_masked',
            'stripe_account_id', 'tax_country',

            # Verification
            'verification_status', 'verification_status_display', 'verification_documents',
            'verified_at', 'verified_by', 'verified_by_name', 'verified_by_email',
            'approved_by', 'approved_by_name', 'approved_by_email', 'approved_at',
            'rejection_reason',

            # Relationships
            'parent_agent', 'parent_relationships', 'child_relationships', 'downline_count',

            # Statistics
            'total_customers', 'active_customers', 'total_transactions',
            'total_revenue_generated', 'total_commissions_earned', 'total_commissions_paid',
            'total_commissions_pending', 'commission_balance', 'commissions_by_level',
            'avg_commission_rate', 'conversion_rate',

            # Metadata
            'metadata', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'agent_code', 'verified_at', 'verified_by',
            'approved_by', 'approved_at', 'created_at', 'updated_at'
        ]

    def get_parent_agent(self, obj):
        """Get parent agent with basic information"""
        parent_rel = obj.parent_relationships.select_related('parent_agent__user').first()
        if parent_rel and parent_rel.parent_agent:
            return AgentBasicSerializer(parent_rel.parent_agent, context=self.context).data
        return None

    def get_referral_url(self, obj):
        """Generate full referral URL"""
        request = self.context.get('request')
        if request and obj.referral_link_slug:
            return f"{request.build_absolute_uri('/')[:-1]}/join/{obj.referral_link_slug}"
        return None

    def get_dashboard_url(self, obj):
        """Generate agent dashboard URL"""
        request = self.context.get('request')
        if request:
            return f"{request.build_absolute_uri('/')[:-1]}/agent/dashboard"
        return None

    # SECURITY: Masked sensitive field getters
    def get_payment_email_masked(self, obj):
        """Return masked payment email for security"""
        if not obj.payment_email:
            return None
        # Mask email: show first 2 chars and domain
        email = obj.payment_email
        if '@' in email:
            local, domain = email.split('@')
            if len(local) > 2:
                return f"{local[:2]}{'*' * (len(local) - 2)}@{domain}"
            return f"{'*' * len(local)}@{domain}"
        return mask_sensitive_data(email, visible_chars=2)

    def get_paypal_email_masked(self, obj):
        """Return masked PayPal email for security"""
        if not obj.paypal_email:
            return None
        # Mask email: show first 2 chars and domain
        email = obj.paypal_email
        if '@' in email:
            local, domain = email.split('@')
            if len(local) > 2:
                return f"{local[:2]}{'*' * (len(local) - 2)}@{domain}"
            return f"{'*' * len(local)}@{domain}"
        return mask_sensitive_data(email, visible_chars=2)

    def get_tax_id_masked(self, obj):
        """Return masked tax ID for security (show last 4 digits only)"""
        if not obj.tax_id:
            return None
        return mask_sensitive_data(obj.tax_id, visible_chars=4)

    def get_downline_count(self, obj):
        """Get total number of agents in downline (all levels)"""
        return obj.child_relationships.count()

    def get_total_customers(self, obj):
        """Get total number of customers referred by this agent"""
        return obj.referred_customers.count()

    def get_active_customers(self, obj):
        """Get number of active customers"""
        return obj.referred_customers.filter(is_active=True).count()

    def get_total_transactions(self, obj):
        """Get total number of transactions from this agent's referrals"""
        return obj.transactions.count()

    def get_total_revenue_generated(self, obj):
        """Get total revenue from transactions this agent was involved in"""
        total = obj.transactions.filter(
            status='completed'
        ).aggregate(total=Sum('total_amount'))['total']
        return float(total) if total else 0.0

    def get_total_commissions_earned(self, obj):
        """Get total commissions earned by this agent (all statuses)"""
        from apps.commissions.models import Commission
        total = Commission.objects.filter(agent=obj).aggregate(
            total=Sum('commission_amount')
        )['total']
        return float(total) if total else 0.0

    def get_total_commissions_paid(self, obj):
        """Get total commissions paid to this agent"""
        from apps.commissions.models import Commission
        total = Commission.objects.filter(
            agent=obj, status='paid'
        ).aggregate(total=Sum('commission_amount'))['total']
        return float(total) if total else 0.0

    def get_total_commissions_pending(self, obj):
        """Get total pending/approved commissions not yet paid"""
        from apps.commissions.models import Commission
        total = Commission.objects.filter(
            agent=obj, status__in=['pending', 'approved']
        ).aggregate(total=Sum('commission_amount'))['total']
        return float(total) if total else 0.0

    def get_commission_balance(self, obj):
        """Get commission balance (earned - paid)"""
        earned = self.get_total_commissions_earned(obj)
        paid = self.get_total_commissions_paid(obj)
        return earned - paid

    def get_commissions_by_level(self, obj):
        """Get commission breakdown by level"""
        from apps.commissions.models import Commission
        commissions = Commission.objects.filter(agent=obj).values('level').annotate(
            total=Sum('commission_amount'),
            count=Sum('id')
        )
        return {
            f"level_{c['level']}": {
                'total': float(c['total']) if c['total'] else 0.0,
                'count': c['count'] or 0
            }
            for c in commissions
        }

    def get_avg_commission_rate(self, obj):
        """Calculate average commission rate"""
        from apps.commissions.models import Commission
        avg = Commission.objects.filter(agent=obj).aggregate(
            avg_rate=Sum('commission_rate')
        )['avg_rate']
        return float(avg) if avg else 0.0

    def get_conversion_rate(self, obj):
        """Calculate conversion rate (customers who made purchases)"""
        total_customers = obj.referred_customers.count()
        if total_customers == 0:
            return 0.0
        customers_with_purchases = obj.referred_customers.filter(
            transactions__status='completed'
        ).distinct().count()
        return (customers_with_purchases / total_customers) * 100


class AgentCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating agents.

    Can auto-create a user account if 'user' is not provided.
    Provide first_name, last_name, email, and optionally phone to auto-create user.
    """

    # Optional fields for auto-creating user
    first_name = serializers.CharField(
        required=False,
        write_only=True,
        help_text='Required if user is not provided - will auto-create user account'
    )
    last_name = serializers.CharField(
        required=False,
        write_only=True,
        help_text='Required if user is not provided - will auto-create user account'
    )
    email = serializers.EmailField(
        required=False,
        write_only=True,
        help_text='Required if user is not provided - will auto-create user account'
    )
    phone = serializers.CharField(
        required=False,
        write_only=True,
        allow_blank=True,
        help_text='Optional - will be set on auto-created user account'
    )
    password = serializers.CharField(
        required=False,
        write_only=True,
        help_text='Required if user is not provided - password for new user account'
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make user field optional
        self.fields['user'].required = False
        self.fields['user'].allow_null = True
        self.fields['user'].help_text = 'Existing user ID. If not provided, will create new user from first_name, last_name, email, password'

    class Meta:
        model = Agent
        fields = [
            'id', 'agent_code', 'referral_link_slug',
            'user', 'first_name', 'last_name', 'email', 'phone', 'password',
            'tier_level', 'payment_email',
            'payment_method', 'paypal_email', 'stripe_account_id',
            'tax_id', 'tax_country', 'metadata'
        ]
        read_only_fields = ['id', 'agent_code', 'referral_link_slug']

    def validate(self, attrs):
        """Validate that either user is provided OR user creation fields are provided"""
        user = attrs.get('user')
        first_name = attrs.get('first_name')
        last_name = attrs.get('last_name')
        email = attrs.get('email')
        password = attrs.get('password')

        # If user field is in attrs and has a value, we're using existing user
        if 'user' in attrs and user is not None:
            return attrs

        # If no user provided, require fields to create one
        missing_fields = []
        if not first_name:
            missing_fields.append('first_name')
        if not last_name:
            missing_fields.append('last_name')
        if not email:
            missing_fields.append('email')
        if not password:
            missing_fields.append('password')

        if missing_fields:
            raise serializers.ValidationError({
                'user': f'Either provide existing user ID, or provide {", ".join(missing_fields)} to auto-create user account'
            })

        return attrs

    def create(self, validated_data):
        """Generate agent code and referral link slug, optionally auto-create user"""
        from django.utils.crypto import get_random_string
        from django.utils.text import slugify
        from django.contrib.auth import get_user_model

        User = get_user_model()

        # Extract user creation fields
        first_name = validated_data.pop('first_name', None)
        last_name = validated_data.pop('last_name', None)
        email = validated_data.pop('email', None)
        phone = validated_data.pop('phone', None)
        password = validated_data.pop('password', None)

        # Auto-create user if not provided
        if 'user' not in validated_data or validated_data['user'] is None:
            user = User.objects.create_user(
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                phone=phone or ''
            )
            validated_data['user'] = user

        # Generate unique agent code
        while True:
            agent_code = f"AGT-{get_random_string(8, '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ')}"
            if not Agent.objects.filter(agent_code=agent_code).exists():
                break

        # Generate unique referral link slug
        user = validated_data['user']
        base_slug = slugify(f"{user.first_name}-{user.last_name}")
        slug = base_slug
        counter = 1
        while Agent.objects.filter(referral_link_slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1

        validated_data['agent_code'] = agent_code
        validated_data['referral_link_slug'] = slug

        return super().create(validated_data)


class AgentUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating agents"""

    class Meta:
        model = Agent
        fields = [
            'status', 'tier_level', 'payment_email',
            'payment_method', 'paypal_email', 'stripe_account_id',
            'tax_id', 'tax_country', 'verification_documents', 'metadata'
        ]


class AgentDashboardSerializer(serializers.Serializer):
    """Serializer for agent dashboard data"""

    agent = AgentDetailSerializer()
    stats = serializers.DictField()
    recent_customers = serializers.ListField()
    recent_transactions = serializers.ListField()
    recent_commissions = serializers.ListField()
    downline_agents = serializers.ListField()
