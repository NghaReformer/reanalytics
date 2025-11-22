"""
Customer models for ReAnalytics & Consulting
"""

import uuid
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _


class Customer(models.Model):
    """
    Customers are separate from users.
    A customer is someone who purchases services/products.
    They may or may not have a user account.
    """

    CUSTOMER_TYPE_CHOICES = [
        ('individual', 'Individual'),
        ('student', 'Student'),
        ('corporate', 'Corporate'),
        ('government', 'Government'),
    ]

    PAYMENT_STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('suspended', 'Suspended'),
        ('defaulted', 'Defaulted'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Optional user account
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='customer_profile'
    )

    # Customer identification
    customer_number = models.CharField(_('customer number'), max_length=50, unique=True)
    first_name = models.CharField(_('first name'), max_length=100)
    last_name = models.CharField(_('last name'), max_length=100)
    email = models.EmailField(_('email'), blank=True)
    phone = models.CharField(_('phone'), max_length=50, blank=True)
    date_of_birth = models.DateField(_('date of birth'), null=True, blank=True)
    gender = models.CharField(_('gender'), max_length=20, blank=True)

    # Geographic
    country = models.ForeignKey(
        'geography.Country',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='customers'
    )
    region_1 = models.ForeignKey(
        'geography.Region',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='customers_region_1'
    )
    region_2 = models.ForeignKey(
        'geography.Region',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='customers_region_2'
    )
    city = models.CharField(_('city'), max_length=100, blank=True)
    address = models.TextField(_('address'), blank=True)
    postal_code = models.CharField(_('postal code'), max_length=20, blank=True)
    latitude = models.DecimalField(_('latitude'), max_digits=10, decimal_places=8, null=True, blank=True)
    longitude = models.DecimalField(_('longitude'), max_digits=11, decimal_places=8, null=True, blank=True)

    # Educational/Organizational affiliation
    school = models.ForeignKey(
        'schools.School',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='customers'
    )
    faculty = models.ForeignKey(
        'schools.SchoolFaculty',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='customers'
    )
    specialization = models.ForeignKey(
        'schools.Specialization',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='customers'
    )
    student_id = models.CharField(_('student ID'), max_length=100, blank=True)
    enrollment_year = models.IntegerField(_('enrollment year'), null=True, blank=True)
    graduation_year = models.IntegerField(_('graduation year'), null=True, blank=True)

    # Referral information
    referred_by_agent = models.ForeignKey(
        'agents.Agent',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='referred_customers'
    )
    parent_agent = models.ForeignKey(
        'agents.Agent',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='indirect_customers'
    )
    referral_path = models.TextField(_('referral path'), blank=True)
    referral_level = models.IntegerField(_('referral level'), null=True, blank=True)

    # Customer categorization
    customer_type = models.CharField(_('customer type'), max_length=50, choices=CUSTOMER_TYPE_CHOICES, blank=True)
    customer_segment = models.CharField(_('customer segment'), max_length=50, blank=True)

    # Payment & status
    payment_status = models.CharField(_('payment status'), max_length=50, choices=PAYMENT_STATUS_CHOICES, default='active')
    credit_limit = models.DecimalField(_('credit limit'), max_digits=10, decimal_places=2, null=True, blank=True)
    outstanding_balance = models.DecimalField(_('outstanding balance'), max_digits=10, decimal_places=2, default=0)
    total_lifetime_value = models.DecimalField(_('total lifetime value'), max_digits=12, decimal_places=2, default=0)

    # Additional fields
    longitude_precise = models.DecimalField(_('longitude precise'), max_digits=11, decimal_places=8, null=True, blank=True)
    imel_code = models.CharField(_('iMel code'), max_length=50, blank=True)
    ratebreach = models.CharField(_('ratebreach'), max_length=50, blank=True)

    # Status
    is_active = models.BooleanField(_('active'), default=True)
    registration_source = models.CharField(_('registration source'), max_length=50, blank=True)

    # Agent Application (Customer can become an agent)
    wants_to_become_agent = models.BooleanField(
        _('wants to become agent'),
        default=False,
        help_text='Customer expressed interest in becoming an agent'
    )
    agent_application_status = models.CharField(
        _('agent application status'),
        max_length=20,
        choices=[
            ('not_applied', 'Not Applied'),
            ('pending', 'Pending Review'),
            ('under_review', 'Under Review'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
            ('converted', 'Converted to Agent'),
        ],
        default='not_applied',
        blank=True
    )
    agent_application_date = models.DateTimeField(
        _('agent application date'),
        null=True,
        blank=True,
        help_text='Date when customer applied to become an agent'
    )
    agent_application_notes = models.TextField(
        _('agent application notes'),
        blank=True,
        help_text='Notes about the agent application'
    )
    converted_to_agent = models.OneToOneField(
        'agents.Agent',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='converted_from_customer',
        help_text='Reference to Agent record if customer was converted'
    )

    # Metadata
    notes = models.TextField(_('notes'), blank=True)
    metadata = models.JSONField(_('metadata'), default=dict, blank=True)

    # Timestamps
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)
    last_purchase_at = models.DateTimeField(_('last purchase at'), null=True, blank=True)

    class Meta:
        db_table = 'customers'
        verbose_name = _('customer')
        verbose_name_plural = _('customers')
        indexes = [
            # Unique field indexes
            models.Index(fields=['customer_number']),
            models.Index(fields=['email']),
            models.Index(fields=['phone']),
            # Foreign key indexes
            models.Index(fields=['user']),
            models.Index(fields=['referred_by_agent']),
            models.Index(fields=['parent_agent']),
            models.Index(fields=['converted_to_agent']),
            models.Index(fields=['school']),
            models.Index(fields=['faculty']),
            models.Index(fields=['specialization']),
            models.Index(fields=['country']),
            models.Index(fields=['region_1']),
            models.Index(fields=['region_2']),
            # Query filter indexes
            models.Index(fields=['payment_status']),
            models.Index(fields=['customer_type']),
            models.Index(fields=['is_active']),
            models.Index(fields=['agent_application_status']),
            models.Index(fields=['wants_to_become_agent']),
            # Timestamp indexes
            models.Index(fields=['created_at']),
            models.Index(fields=['last_purchase_at']),
            # Composite indexes for common queries
            models.Index(fields=['referred_by_agent', 'is_active']),
            models.Index(fields=['agent_application_status', 'created_at']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.customer_number} - {self.get_full_name()}"

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    def apply_to_become_agent(self, notes=''):
        """Customer applies to become an agent"""
        from django.utils import timezone

        if self.agent_application_status in ['pending', 'under_review', 'approved', 'converted']:
            return False, "Application already submitted or processed"

        self.wants_to_become_agent = True
        self.agent_application_status = 'pending'
        self.agent_application_date = timezone.now()
        self.agent_application_notes = notes
        self.save()

        return True, "Application submitted successfully"

    def approve_agent_application(self, approved_by=None):
        """Approve customer's agent application"""
        if self.agent_application_status != 'pending' and self.agent_application_status != 'under_review':
            return False, "Application is not in reviewable status"

        self.agent_application_status = 'approved'
        self.save()

        return True, "Application approved"

    def convert_to_agent(self, agent_code=None, approved_by=None):
        """
        Convert customer to agent with database locking to prevent race conditions
        SECURITY: Uses select_for_update to ensure atomic conversion
        """
        from apps.agents.models import Agent
        from django.utils import timezone
        from django.db import transaction

        with transaction.atomic():
            # Lock the customer row to prevent concurrent conversions
            customer = Customer.objects.select_for_update().get(pk=self.pk)

            if customer.converted_to_agent:
                return False, "Customer already converted to agent", customer.converted_to_agent

            if customer.agent_application_status != 'approved':
                return False, "Application must be approved first", None

            # Generate unique agent code
            if not agent_code:
                agent_code = f"AGT-{uuid.uuid4().hex[:8].upper()}"

            # Ensure agent code is unique (double-check with retry)
            max_attempts = 5
            for attempt in range(max_attempts):
                if not Agent.objects.filter(agent_code=agent_code).exists():
                    break
                agent_code = f"AGT-{uuid.uuid4().hex[:8].upper()}"
            else:
                return False, "Failed to generate unique agent code", None

            # Create agent record
            agent = Agent.objects.create(
                user=customer.user,
                agent_code=agent_code,
                first_name=customer.first_name,
                last_name=customer.last_name,
                email=customer.email,
                phone=customer.phone,
                country=customer.country,
                region=customer.region_1,
                city=customer.city,
                address=customer.address,
                parent_agent=customer.referred_by_agent,  # Their referrer becomes their upline
                status='active',
                approved_by=approved_by,
                approved_at=timezone.now(),
                verified_by=approved_by,
                verified_at=timezone.now(),
            )

            # Link customer to agent
            customer.converted_to_agent = agent
            customer.agent_application_status = 'converted'
            customer.save()

            return True, "Successfully converted to agent", agent

    def reject_agent_application(self, reason=''):
        """Reject customer's agent application"""
        if self.agent_application_status not in ['pending', 'under_review']:
            return False, "Application is not in reviewable status"

        self.agent_application_status = 'rejected'
        if reason:
            self.agent_application_notes += f"\n\nRejection reason: {reason}"
        self.save()

        return True, "Application rejected"


class CustomerLocation(models.Model):
    """Customer locations"""

    LOCATION_TYPE_CHOICES = [
        ('billing', 'Billing'),
        ('shipping', 'Shipping'),
        ('detected', 'Detected'),
    ]

    id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='locations'
    )
    location_type = models.CharField(_('location type'), max_length=20, choices=LOCATION_TYPE_CHOICES)

    # Address
    country_code = models.CharField(_('country code'), max_length=2)
    country_name = models.CharField(_('country name'), max_length=100, blank=True)
    state_province = models.CharField(_('state/province'), max_length=100, blank=True)
    city = models.CharField(_('city'), max_length=100, blank=True)
    postal_code = models.CharField(_('postal code'), max_length=20, blank=True)
    address_line1 = models.TextField(_('address line 1'), blank=True)
    address_line2 = models.TextField(_('address line 2'), blank=True)

    # Coordinates
    latitude = models.DecimalField(_('latitude'), max_digits=10, decimal_places=8, null=True, blank=True)
    longitude = models.DecimalField(_('longitude'), max_digits=11, decimal_places=8, null=True, blank=True)

    # Timezone
    timezone = models.CharField(_('timezone'), max_length=50, blank=True)

    # Priority
    is_primary = models.BooleanField(_('is primary'), default=False)

    # Detection
    detected_from_ip = models.GenericIPAddressField(_('detected from IP'), null=True, blank=True)
    detected_at = models.DateTimeField(_('detected at'), null=True, blank=True)

    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)

    class Meta:
        db_table = 'customer_locations'
        verbose_name = _('customer location')
        verbose_name_plural = _('customer locations')
        indexes = [
            models.Index(fields=['customer']),
            models.Index(fields=['country_code']),
            models.Index(fields=['customer', 'is_primary']),
        ]

    def __str__(self):
        return f"{self.customer.get_full_name()} - {self.location_type}"


class CustomerSatisfaction(models.Model):
    """Customer satisfaction tracking"""

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('acknowledged', 'Acknowledged'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
    ]

    id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='satisfaction_records'
    )
    transaction = models.ForeignKey(
        'transactions.Transaction',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='satisfaction_records'
    )

    # Satisfaction metrics
    satisfaction_level = models.IntegerField(_('satisfaction level'), help_text='1-5 scale')
    service_quality = models.IntegerField(_('service quality'), null=True, blank=True)
    value_for_money = models.IntegerField(_('value for money'), null=True, blank=True)
    would_recommend = models.BooleanField(_('would recommend'), null=True, blank=True)

    # Feedback
    feedback_text = models.TextField(_('feedback text'), blank=True)
    feedback_category = models.CharField(_('feedback category'), max_length=50, blank=True)

    # Response
    responded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='satisfaction_responses'
    )
    responded_at = models.DateTimeField(_('responded at'), null=True, blank=True)
    response_text = models.TextField(_('response text'), blank=True)

    # Status
    status = models.CharField(_('status'), max_length=20, choices=STATUS_CHOICES, default='pending')

    created_at = models.DateTimeField(_('created at'), auto_now_add=True)

    class Meta:
        db_table = 'customer_satisfaction'
        verbose_name = _('customer satisfaction')
        verbose_name_plural = _('customer satisfaction records')
        indexes = [
            models.Index(fields=['customer']),
            models.Index(fields=['satisfaction_level']),
            models.Index(fields=['status']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.customer.get_full_name()} - {self.satisfaction_level}/5"
