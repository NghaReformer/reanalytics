#!/bin/bash
# Script to create remaining model files for ReAnalytics & Consulting

# Create products models
cat > apps/products/models.py << 'EOF'
"""
Product models for ReAnalytics & Consulting
"""

import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _


class ProductCategory(models.Model):
    """Product categories"""

    id = models.AutoField(primary_key=True)
    name = models.CharField(_('name'), max_length=100)
    slug = models.SlugField(_('slug'), max_length=100, unique=True)
    description = models.TextField(_('description'), blank=True)
    parent_category = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='child_categories'
    )
    sort_order = models.IntegerField(_('sort order'), default=0)
    is_active = models.BooleanField(_('active'), default=True)
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)

    class Meta:
        db_table = 'product_categories'
        verbose_name = _('product category')
        verbose_name_plural = _('product categories')
        indexes = [
            models.Index(fields=['slug']),
            models.Index(fields=['parent_category']),
        ]
        ordering = ['sort_order', 'name']

    def __str__(self):
        return self.name


class Product(models.Model):
    """Products (courses, services, certifications)"""

    PRODUCT_TYPE_CHOICES = [
        ('course', 'Course'),
        ('service', 'Service'),
        ('product', 'Product'),
        ('certification', 'Certification'),
    ]

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('archived', 'Archived'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='products'
    )
    name = models.CharField(_('name'), max_length=255)
    slug = models.SlugField(_('slug'), max_length=255, unique=True)
    description = models.TextField(_('description'), blank=True)
    long_description = models.TextField(_('long description'), blank=True)
    product_type = models.CharField(_('product type'), max_length=50, choices=PRODUCT_TYPE_CHOICES)
    status = models.CharField(_('status'), max_length=20, choices=STATUS_CHOICES, default='draft')

    # Course-specific
    curriculum = models.JSONField(_('curriculum'), default=dict, blank=True)
    duration_days = models.IntegerField(_('duration in days'), null=True, blank=True)
    difficulty_level = models.CharField(_('difficulty level'), max_length=20, blank=True)

    # Certification-specific
    certification_provider = models.CharField(_('certification provider'), max_length=100, blank=True)
    certification_code = models.CharField(_('certification code'), max_length=100, blank=True)
    exam_duration_minutes = models.IntegerField(_('exam duration (minutes)'), null=True, blank=True)

    # Media
    thumbnail_url = models.URLField(_('thumbnail URL'), max_length=500, blank=True)
    preview_video_url = models.URLField(_('preview video URL'), max_length=500, blank=True)

    # SEO
    meta_title = models.CharField(_('meta title'), max_length=255, blank=True)
    meta_description = models.TextField(_('meta description'), blank=True)

    # Metadata
    metadata = models.JSONField(_('metadata'), default=dict, blank=True)
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)

    class Meta:
        db_table = 'products'
        verbose_name = _('product')
        verbose_name_plural = _('products')
        indexes = [
            models.Index(fields=['slug']),
            models.Index(fields=['product_type']),
            models.Index(fields=['status']),
            models.Index(fields=['category']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class ProductPrice(models.Model):
    """Product pricing (SCD Type 2)"""

    PRICE_TYPE_CHOICES = [
        ('one_time', 'One Time'),
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('annual', 'Annual'),
        ('custom', 'Custom'),
    ]

    id = models.AutoField(primary_key=True)
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='prices'
    )
    price_type = models.CharField(_('price type'), max_length=50, choices=PRICE_TYPE_CHOICES)
    billing_interval_days = models.IntegerField(_('billing interval (days)'), null=True, blank=True)

    # Pricing
    currency = models.CharField(_('currency'), max_length=3, default='USD')
    amount = models.DecimalField(_('amount'), max_digits=10, decimal_places=2)
    setup_fee = models.DecimalField(_('setup fee'), max_digits=10, decimal_places=2, default=0)

    # Trial
    trial_days = models.IntegerField(_('trial days'), default=0)
    trial_amount = models.DecimalField(_('trial amount'), max_digits=10, decimal_places=2, default=0)

    # SCD Type 2
    effective_from = models.DateTimeField(_('effective from'))
    effective_to = models.DateTimeField(_('effective to'), null=True, blank=True)
    is_current = models.BooleanField(_('is current'), default=True)
    version = models.IntegerField(_('version'), default=1)

    created_at = models.DateTimeField(_('created at'), auto_now_add=True)

    class Meta:
        db_table = 'product_prices'
        verbose_name = _('product price')
        verbose_name_plural = _('product prices')
        indexes = [
            models.Index(fields=['product', 'is_current']),
            models.Index(fields=['effective_from', 'effective_to']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.product.name} - {self.price_type} - {self.currency} {self.amount}"
EOF

echo "Created products models"

# Create customers models
cat > apps/customers/models.py << 'EOF'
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
            models.Index(fields=['customer_number']),
            models.Index(fields=['email']),
            models.Index(fields=['phone']),
            models.Index(fields=['referred_by_agent']),
            models.Index(fields=['school']),
            models.Index(fields=['payment_status']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.customer_number} - {self.get_full_name()}"

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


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
EOF

echo "Created customers models"
echo "All model files created successfully!"
