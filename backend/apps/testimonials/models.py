"""
Testimonial models for ReAnalytics & Consulting
"""

import uuid
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _


class Testimonial(models.Model):
    """
    Customer testimonials with approval workflow and rating system.
    Supports display on website and featured testimonials.
    """

    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('published', 'Published'),
        ('archived', 'Archived'),
    ]

    TESTIMONIAL_TYPE_CHOICES = [
        ('text', 'Text Only'),
        ('video', 'Video'),
        ('audio', 'Audio'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    testimonial_number = models.CharField(
        _('testimonial number'),
        max_length=50,
        unique=True,
        db_index=True,
        help_text='Unique testimonial identifier'
    )

    # Customer relationship
    customer = models.ForeignKey(
        'customers.Customer',
        on_delete=models.CASCADE,
        related_name='testimonials',
        verbose_name=_('customer')
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='testimonials',
        verbose_name=_('user')
    )

    # Optional product/service reference
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='testimonials',
        verbose_name=_('product'),
        help_text='Product/service this testimonial is about'
    )
    transaction = models.ForeignKey(
        'transactions.Transaction',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='testimonials',
        verbose_name=_('transaction'),
        help_text='Related transaction'
    )

    # Testimonial content
    testimonial_type = models.CharField(
        _('testimonial type'),
        max_length=20,
        choices=TESTIMONIAL_TYPE_CHOICES,
        default='text'
    )
    title = models.CharField(
        _('title'),
        max_length=255,
        blank=True,
        help_text='Optional headline for the testimonial'
    )
    content = models.TextField(
        _('content'),
        help_text='Testimonial text'
    )
    excerpt = models.CharField(
        _('excerpt'),
        max_length=500,
        blank=True,
        help_text='Short excerpt for previews (auto-generated if blank)'
    )

    # Media
    video_url = models.URLField(
        _('video URL'),
        max_length=500,
        blank=True,
        help_text='URL to video testimonial'
    )
    audio_url = models.URLField(
        _('audio URL'),
        max_length=500,
        blank=True,
        help_text='URL to audio testimonial'
    )
    photo_url = models.URLField(
        _('photo URL'),
        max_length=500,
        blank=True,
        help_text='Customer photo/avatar'
    )
    thumbnail_url = models.URLField(
        _('thumbnail URL'),
        max_length=500,
        blank=True
    )

    # Rating (1-5 stars)
    rating = models.IntegerField(
        _('rating'),
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text='Rating from 1 to 5 stars',
        db_index=True
    )

    # Additional rating dimensions
    service_quality_rating = models.IntegerField(
        _('service quality rating'),
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        null=True,
        blank=True,
        help_text='Specific rating for service quality'
    )
    value_for_money_rating = models.IntegerField(
        _('value for money rating'),
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        null=True,
        blank=True,
        help_text='Specific rating for value for money'
    )
    would_recommend = models.BooleanField(
        _('would recommend'),
        null=True,
        blank=True,
        help_text='Would customer recommend to others?'
    )

    # Display settings
    is_featured = models.BooleanField(
        _('featured'),
        default=False,
        db_index=True,
        help_text='Display on homepage or featured section'
    )
    display_on_website = models.BooleanField(
        _('display on website'),
        default=False,
        db_index=True,
        help_text='Show on public website'
    )
    display_order = models.IntegerField(
        _('display order'),
        default=0,
        help_text='Order for displaying testimonials (lower numbers first)'
    )

    # Display customer info
    display_customer_name = models.BooleanField(
        _('display customer name'),
        default=True,
        help_text='Show customer name on website'
    )
    display_customer_photo = models.BooleanField(
        _('display customer photo'),
        default=True,
        help_text='Show customer photo on website'
    )
    display_customer_location = models.BooleanField(
        _('display customer location'),
        default=True,
        help_text='Show customer city/country'
    )
    custom_display_name = models.CharField(
        _('custom display name'),
        max_length=255,
        blank=True,
        help_text='Alternative name to display (e.g., "John D." for privacy)'
    )

    # Status and workflow
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        db_index=True
    )

    # Approval workflow
    submitted_at = models.DateTimeField(
        _('submitted at'),
        null=True,
        blank=True,
        help_text='When testimonial was submitted by customer'
    )
    reviewed_at = models.DateTimeField(
        _('reviewed at'),
        null=True,
        blank=True
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_testimonials',
        verbose_name=_('reviewed by')
    )
    published_at = models.DateTimeField(
        _('published at'),
        null=True,
        blank=True,
        db_index=True
    )
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='published_testimonials',
        verbose_name=_('published by')
    )

    # Rejection details
    rejection_reason = models.TextField(
        _('rejection reason'),
        blank=True,
        help_text='Internal reason for rejection'
    )
    rejection_notes = models.TextField(
        _('rejection notes'),
        blank=True,
        help_text='Feedback to customer about rejection'
    )

    # Moderation
    is_verified = models.BooleanField(
        _('verified'),
        default=False,
        help_text='Verified as legitimate testimonial'
    )
    verified_at = models.DateTimeField(
        _('verified at'),
        null=True,
        blank=True
    )
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_testimonials',
        verbose_name=_('verified by')
    )

    # Engagement metrics
    views_count = models.IntegerField(
        _('views count'),
        default=0,
        help_text='Number of times testimonial was viewed'
    )
    likes_count = models.IntegerField(
        _('likes count'),
        default=0,
        help_text='Number of likes/helpful votes'
    )
    shares_count = models.IntegerField(
        _('shares count'),
        default=0,
        help_text='Number of social shares'
    )

    # SEO
    meta_title = models.CharField(
        _('meta title'),
        max_length=255,
        blank=True
    )
    meta_description = models.TextField(
        _('meta description'),
        blank=True
    )

    # Tags for categorization
    tags = models.JSONField(
        _('tags'),
        default=list,
        blank=True,
        help_text='Tags for categorizing testimonials (e.g., ["success-story", "career-change"])'
    )

    # Source tracking
    source = models.CharField(
        _('source'),
        max_length=100,
        blank=True,
        help_text='Where testimonial came from (e.g., "email", "survey", "website-form")'
    )
    solicited = models.BooleanField(
        _('solicited'),
        default=False,
        help_text='Was this testimonial requested by the company?'
    )

    # Customer info snapshot (at time of testimonial)
    customer_name_snapshot = models.CharField(
        _('customer name (snapshot)'),
        max_length=255,
        blank=True,
        help_text='Customer name at time of testimonial'
    )
    customer_email_snapshot = models.EmailField(
        _('customer email (snapshot)'),
        blank=True
    )
    customer_location_snapshot = models.CharField(
        _('customer location (snapshot)'),
        max_length=255,
        blank=True,
        help_text='Customer city/country at time of testimonial'
    )
    customer_title_snapshot = models.CharField(
        _('customer title (snapshot)'),
        max_length=255,
        blank=True,
        help_text='Job title/position at time of testimonial'
    )
    customer_company_snapshot = models.CharField(
        _('customer company (snapshot)'),
        max_length=255,
        blank=True,
        help_text='Company name at time of testimonial'
    )

    # Consent and legal
    consent_given = models.BooleanField(
        _('consent given'),
        default=False,
        help_text='Customer consented to public display'
    )
    consent_date = models.DateTimeField(
        _('consent date'),
        null=True,
        blank=True
    )
    consent_ip = models.GenericIPAddressField(
        _('consent IP'),
        null=True,
        blank=True,
        help_text='IP address where consent was given'
    )

    # Internal notes
    internal_notes = models.TextField(
        _('internal notes'),
        blank=True,
        help_text='Internal notes not visible to customers'
    )

    # Metadata
    metadata = models.JSONField(
        _('metadata'),
        default=dict,
        blank=True,
        help_text='Additional flexible data'
    )

    # Timestamps
    created_at = models.DateTimeField(
        _('created at'),
        auto_now_add=True,
        db_index=True
    )
    updated_at = models.DateTimeField(
        _('updated at'),
        auto_now=True
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_testimonials',
        verbose_name=_('created by')
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='updated_testimonials',
        verbose_name=_('updated by')
    )

    class Meta:
        db_table = 'testimonials'
        verbose_name = _('testimonial')
        verbose_name_plural = _('testimonials')
        indexes = [
            models.Index(fields=['testimonial_number']),
            models.Index(fields=['customer']),
            models.Index(fields=['product']),
            models.Index(fields=['status']),
            models.Index(fields=['rating']),
            models.Index(fields=['is_featured']),
            models.Index(fields=['display_on_website']),
            models.Index(fields=['published_at']),
            models.Index(fields=['created_at']),
            models.Index(fields=['status', 'rating']),
            models.Index(fields=['display_on_website', 'is_featured']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.testimonial_number} - {self.customer.get_full_name()} - {self.rating} stars"

    def save(self, *args, **kwargs):
        """Auto-generate excerpt if not provided"""
        if not self.excerpt and self.content:
            # Create excerpt from first 500 characters
            self.excerpt = self.content[:497] + '...' if len(self.content) > 500 else self.content

        # Snapshot customer info if not already set
        if not self.customer_name_snapshot:
            self.customer_name_snapshot = self.customer.get_full_name()
        if not self.customer_email_snapshot:
            self.customer_email_snapshot = self.customer.email
        if not self.customer_location_snapshot and self.customer.city:
            location_parts = [self.customer.city]
            if self.customer.country:
                location_parts.append(self.customer.country.name)
            self.customer_location_snapshot = ', '.join(location_parts)

        super().save(*args, **kwargs)

    def approve(self, user):
        """Approve testimonial"""
        from django.utils import timezone

        self.status = 'approved'
        self.reviewed_at = timezone.now()
        self.reviewed_by = user
        self.save()

    def reject(self, user, reason=''):
        """Reject testimonial"""
        from django.utils import timezone

        self.status = 'rejected'
        self.reviewed_at = timezone.now()
        self.reviewed_by = user
        self.rejection_reason = reason
        self.save()

    def publish(self, user):
        """Publish testimonial to website"""
        from django.utils import timezone

        if self.status != 'approved':
            self.status = 'approved'
            self.reviewed_at = timezone.now()
            self.reviewed_by = user

        self.status = 'published'
        self.published_at = timezone.now()
        self.published_by = user
        self.display_on_website = True
        self.save()

    def unpublish(self):
        """Remove from website"""
        self.display_on_website = False
        self.save()

    def archive(self):
        """Archive testimonial"""
        self.status = 'archived'
        self.display_on_website = False
        self.is_featured = False
        self.save()

    def increment_views(self):
        """Increment view count"""
        self.views_count += 1
        self.save(update_fields=['views_count'])

    def increment_likes(self):
        """Increment like count"""
        self.likes_count += 1
        self.save(update_fields=['likes_count'])

    def increment_shares(self):
        """Increment share count"""
        self.shares_count += 1
        self.save(update_fields=['shares_count'])

    @property
    def display_name(self):
        """Get name to display publicly"""
        if self.custom_display_name:
            return self.custom_display_name
        if self.display_customer_name:
            return self.customer_name_snapshot or self.customer.get_full_name()
        return 'Anonymous Customer'

    @property
    def rating_stars_display(self):
        """Get star rating display"""
        return '★' * self.rating + '☆' * (5 - self.rating)

    @property
    def is_published(self):
        """Check if testimonial is published"""
        return self.status == 'published' and self.display_on_website


class TestimonialResponse(models.Model):
    """
    Company responses to testimonials (optional feature)
    """

    id = models.AutoField(primary_key=True)
    testimonial = models.OneToOneField(
        Testimonial,
        on_delete=models.CASCADE,
        related_name='response',
        verbose_name=_('testimonial')
    )
    content = models.TextField(
        _('response content'),
        help_text='Company response to the testimonial'
    )

    # Author
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='testimonial_responses',
        verbose_name=_('author')
    )
    author_name = models.CharField(
        _('author name'),
        max_length=255,
        blank=True,
        help_text='Name to display (e.g., "John, Customer Success Manager")'
    )
    author_title = models.CharField(
        _('author title'),
        max_length=255,
        blank=True
    )

    # Display
    display_on_website = models.BooleanField(
        _('display on website'),
        default=True
    )

    # Timestamps
    created_at = models.DateTimeField(
        _('created at'),
        auto_now_add=True
    )
    updated_at = models.DateTimeField(
        _('updated at'),
        auto_now=True
    )

    class Meta:
        db_table = 'testimonial_responses'
        verbose_name = _('testimonial response')
        verbose_name_plural = _('testimonial responses')
        ordering = ['-created_at']

    def __str__(self):
        return f"Response to {self.testimonial.testimonial_number}"
