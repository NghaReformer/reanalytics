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
