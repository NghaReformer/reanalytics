"""
Core system models for ReAnalytics & Consulting
"""

import uuid
from datetime import timedelta
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.utils import timezone


class SingletonModel(models.Model):
    """
    Abstract base class for singleton models (only one active record allowed)
    """

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        """Ensure only one instance exists"""
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """Prevent deletion"""
        pass

    @classmethod
    def load(cls):
        """Load the singleton instance, create if doesn't exist"""
        obj, created = cls.objects.get_or_create(pk=1)
        return obj


class SystemBranding(SingletonModel):
    """
    System branding configuration (singleton).
    Stores company branding elements like colors, logos, and company information.
    """

    # Company information
    company_name = models.CharField(
        _('company name'),
        max_length=255,
        default='ReAnalytics & Consulting',
        help_text='Official company name'
    )
    company_legal_name = models.CharField(
        _('company legal name'),
        max_length=255,
        blank=True,
        help_text='Legal business name (if different)'
    )
    tagline = models.CharField(
        _('tagline'),
        max_length=255,
        blank=True,
        help_text='Company tagline/slogan'
    )
    description = models.TextField(
        _('description'),
        blank=True,
        help_text='Company description'
    )

    # Brand colors (from requirements: Blue, Yellow, Pink, Green)
    primary_color = models.CharField(
        _('primary color'),
        max_length=7,
        default='#3b4cca',
        help_text='Primary brand color (hex format: #3b4cca - Blue)'
    )
    secondary_color = models.CharField(
        _('secondary color'),
        max_length=7,
        default='#f9ed32',
        help_text='Secondary brand color (hex format: #f9ed32 - Yellow)'
    )
    accent_color_1 = models.CharField(
        _('accent color 1'),
        max_length=7,
        default='#ff1f8f',
        help_text='Accent color 1 (hex format: #ff1f8f - Pink)'
    )
    accent_color_2 = models.CharField(
        _('accent color 2'),
        max_length=7,
        default='#00d084',
        help_text='Accent color 2 (hex format: #00d084 - Green)'
    )
    text_color = models.CharField(
        _('text color'),
        max_length=7,
        default='#000000',
        help_text='Primary text color (hex format)'
    )
    background_color = models.CharField(
        _('background color'),
        max_length=7,
        default='#ffffff',
        help_text='Primary background color (hex format)'
    )

    # Logos and images
    logo_url = models.URLField(
        _('logo URL'),
        max_length=500,
        blank=True,
        help_text='Main company logo URL'
    )
    logo_dark_url = models.URLField(
        _('logo dark URL'),
        max_length=500,
        blank=True,
        help_text='Logo for dark backgrounds'
    )
    logo_icon_url = models.URLField(
        _('logo icon URL'),
        max_length=500,
        blank=True,
        help_text='Icon/favicon version of logo'
    )
    logo_text_url = models.URLField(
        _('logo text URL'),
        max_length=500,
        blank=True,
        help_text='Text-only version of logo'
    )
    favicon_url = models.URLField(
        _('favicon URL'),
        max_length=500,
        blank=True,
        help_text='Favicon URL'
    )
    hero_image_url = models.URLField(
        _('hero image URL'),
        max_length=500,
        blank=True,
        help_text='Hero/banner image for website'
    )
    og_image_url = models.URLField(
        _('OG image URL'),
        max_length=500,
        blank=True,
        help_text='Open Graph image for social sharing'
    )

    # Typography
    primary_font = models.CharField(
        _('primary font'),
        max_length=100,
        default='Inter, sans-serif',
        help_text='Primary font family'
    )
    secondary_font = models.CharField(
        _('secondary font'),
        max_length=100,
        default='Roboto, sans-serif',
        help_text='Secondary font family'
    )
    heading_font = models.CharField(
        _('heading font'),
        max_length=100,
        default='Poppins, sans-serif',
        help_text='Font for headings'
    )

    # Contact information
    contact_email = models.EmailField(
        _('contact email'),
        blank=True,
        help_text='General contact email'
    )
    support_email = models.EmailField(
        _('support email'),
        blank=True,
        help_text='Support email address'
    )
    sales_email = models.EmailField(
        _('sales email'),
        blank=True,
        help_text='Sales inquiries email'
    )
    phone = models.CharField(
        _('phone'),
        max_length=50,
        blank=True,
        help_text='Contact phone number'
    )
    address = models.TextField(
        _('address'),
        blank=True,
        help_text='Physical address'
    )

    # Social media
    website_url = models.URLField(
        _('website URL'),
        max_length=500,
        blank=True,
        help_text='Main website URL'
    )
    facebook_url = models.URLField(
        _('Facebook URL'),
        max_length=500,
        blank=True
    )
    twitter_url = models.URLField(
        _('Twitter URL'),
        max_length=500,
        blank=True
    )
    linkedin_url = models.URLField(
        _('LinkedIn URL'),
        max_length=500,
        blank=True
    )
    instagram_url = models.URLField(
        _('Instagram URL'),
        max_length=500,
        blank=True
    )
    youtube_url = models.URLField(
        _('YouTube URL'),
        max_length=500,
        blank=True
    )
    github_url = models.URLField(
        _('GitHub URL'),
        max_length=500,
        blank=True
    )

    # Legal
    terms_url = models.URLField(
        _('terms URL'),
        max_length=500,
        blank=True,
        help_text='Terms of service URL'
    )
    privacy_url = models.URLField(
        _('privacy URL'),
        max_length=500,
        blank=True,
        help_text='Privacy policy URL'
    )
    copyright_text = models.CharField(
        _('copyright text'),
        max_length=255,
        blank=True,
        help_text='Copyright notice text'
    )

    # Custom CSS/JS
    custom_css = models.TextField(
        _('custom CSS'),
        blank=True,
        help_text='Custom CSS for branding'
    )
    custom_js = models.TextField(
        _('custom JavaScript'),
        blank=True,
        help_text='Custom JavaScript code'
    )

    # Version tracking
    version = models.IntegerField(
        _('version'),
        default=1,
        help_text='Configuration version number'
    )
    is_active = models.BooleanField(
        _('active'),
        default=True
    )

    # Metadata
    metadata = models.JSONField(
        _('metadata'),
        default=dict,
        blank=True,
        help_text='Additional branding settings'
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
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='updated_branding',
        verbose_name=_('updated by')
    )

    class Meta:
        db_table = 'system_branding'
        verbose_name = _('system branding')
        verbose_name_plural = _('system branding')

    def __str__(self):
        return f"{self.company_name} - Branding v{self.version}"

    def save(self, *args, **kwargs):
        """Increment version on save"""
        if self.pk:
            # Existing record, increment version
            self.version += 1
        super().save(*args, **kwargs)


class SystemConfig(SingletonModel):
    """
    System-wide configuration settings (singleton).
    Stores commission rates, payment settings, email templates, and feature flags.
    """

    # Commission settings (defaults from requirements)
    default_commission_level_1_rate = models.DecimalField(
        _('default commission level 1 rate'),
        max_digits=10,
        decimal_places=4,
        default=10.0000,
        help_text='Default L1 commission rate (e.g., 10.0000 = 10%)'
    )
    default_commission_level_2_rate = models.DecimalField(
        _('default commission level 2 rate'),
        max_digits=10,
        decimal_places=4,
        default=5.0000,
        help_text='Default L2 commission rate (e.g., 5.0000 = 5%)'
    )
    default_commission_level_3_rate = models.DecimalField(
        _('default commission level 3 rate'),
        max_digits=10,
        decimal_places=4,
        default=2.0000,
        help_text='Default L3 commission rate (e.g., 2.0000 = 2%)'
    )
    default_commission_level_4_rate = models.DecimalField(
        _('default commission level 4 rate'),
        max_digits=10,
        decimal_places=4,
        null=True,
        blank=True,
        help_text='Default L4 commission rate (optional)'
    )
    default_commission_level_5_rate = models.DecimalField(
        _('default commission level 5 rate'),
        max_digits=10,
        decimal_places=4,
        null=True,
        blank=True,
        help_text='Default L5 commission rate (optional)'
    )
    max_commission_levels = models.IntegerField(
        _('max commission levels'),
        default=3,
        help_text='Maximum number of commission levels'
    )

    # Payment settings (from requirements)
    minimum_payout_amount = models.DecimalField(
        _('minimum payout amount'),
        max_digits=10,
        decimal_places=2,
        default=10.00,
        help_text='Minimum amount for commission payout ($10 default)'
    )
    payout_currency = models.CharField(
        _('payout currency'),
        max_length=3,
        default='USD',
        help_text='Default currency for payouts'
    )
    payout_frequency = models.CharField(
        _('payout frequency'),
        max_length=20,
        default='weekly',
        choices=[
            ('daily', 'Daily'),
            ('weekly', 'Weekly'),
            ('biweekly', 'Bi-weekly'),
            ('monthly', 'Monthly'),
        ],
        help_text='Default payout frequency'
    )
    payout_day_of_week = models.IntegerField(
        _('payout day of week'),
        default=5,
        help_text='Day of week for payouts (0=Monday, 6=Sunday)'
    )
    payout_day_of_month = models.IntegerField(
        _('payout day of month'),
        default=1,
        null=True,
        blank=True,
        help_text='Day of month for monthly payouts'
    )

    # Payment methods
    enable_paypal = models.BooleanField(
        _('enable PayPal'),
        default=True
    )
    enable_stripe = models.BooleanField(
        _('enable Stripe'),
        default=True
    )
    enable_bank_transfer = models.BooleanField(
        _('enable bank transfer'),
        default=True
    )
    enable_check = models.BooleanField(
        _('enable check'),
        default=False
    )

    # Referral link settings
    referral_link_expiry_days = models.IntegerField(
        _('referral link expiry days'),
        default=30,
        help_text='Days until referral attribution expires'
    )
    referral_cookie_duration_days = models.IntegerField(
        _('referral cookie duration days'),
        default=30,
        help_text='Days to keep referral tracking cookie'
    )

    # Agent settings
    require_agent_verification = models.BooleanField(
        _('require agent verification'),
        default=True,
        help_text='Require verification before agent can be active'
    )
    auto_approve_agents = models.BooleanField(
        _('auto-approve agents'),
        default=False,
        help_text='Automatically approve new agent applications'
    )
    agent_minimum_age = models.IntegerField(
        _('agent minimum age'),
        default=18,
        help_text='Minimum age to become an agent'
    )

    # Customer settings
    allow_guest_checkout = models.BooleanField(
        _('allow guest checkout'),
        default=True
    )
    require_email_verification = models.BooleanField(
        _('require email verification'),
        default=True
    )

    # Subscription settings
    trial_period_days = models.IntegerField(
        _('trial period days'),
        default=14,
        help_text='Default trial period in days'
    )
    enable_auto_renewal = models.BooleanField(
        _('enable auto-renewal'),
        default=True
    )
    dunning_max_retries = models.IntegerField(
        _('dunning max retries'),
        default=5,
        help_text='Maximum payment retry attempts'
    )

    # Email settings
    from_email = models.EmailField(
        _('from email'),
        blank=True,
        help_text='Default from email address'
    )
    from_name = models.CharField(
        _('from name'),
        max_length=255,
        blank=True,
        help_text='Default from name for emails'
    )
    reply_to_email = models.EmailField(
        _('reply-to email'),
        blank=True
    )
    enable_email_notifications = models.BooleanField(
        _('enable email notifications'),
        default=True
    )

    # Email templates (store as JSON for flexibility)
    email_templates = models.JSONField(
        _('email templates'),
        default=dict,
        blank=True,
        help_text='Email template configurations'
    )

    # Feature flags
    enable_referral_system = models.BooleanField(
        _('enable referral system'),
        default=True
    )
    enable_testimonials = models.BooleanField(
        _('enable testimonials'),
        default=True
    )
    enable_subscriptions = models.BooleanField(
        _('enable subscriptions'),
        default=True
    )
    enable_quickbooks_sync = models.BooleanField(
        _('enable QuickBooks sync'),
        default=True
    )
    enable_reporting = models.BooleanField(
        _('enable reporting'),
        default=True
    )
    enable_multi_currency = models.BooleanField(
        _('enable multi-currency'),
        default=False
    )
    enable_tax_calculation = models.BooleanField(
        _('enable tax calculation'),
        default=True
    )

    # Maintenance mode
    maintenance_mode = models.BooleanField(
        _('maintenance mode'),
        default=False,
        help_text='Enable maintenance mode (site unavailable)'
    )
    maintenance_message = models.TextField(
        _('maintenance message'),
        blank=True,
        help_text='Message to display during maintenance'
    )

    # Security settings
    session_timeout_minutes = models.IntegerField(
        _('session timeout minutes'),
        default=120,
        help_text='User session timeout in minutes'
    )
    password_min_length = models.IntegerField(
        _('password minimum length'),
        default=8
    )
    require_strong_password = models.BooleanField(
        _('require strong password'),
        default=True
    )
    enable_two_factor_auth = models.BooleanField(
        _('enable two-factor authentication'),
        default=False
    )
    max_login_attempts = models.IntegerField(
        _('max login attempts'),
        default=5,
        help_text='Maximum failed login attempts before lockout'
    )
    lockout_duration_minutes = models.IntegerField(
        _('lockout duration minutes'),
        default=30
    )

    # API settings
    api_rate_limit_per_minute = models.IntegerField(
        _('API rate limit per minute'),
        default=60,
        help_text='API requests per minute per user'
    )
    enable_api = models.BooleanField(
        _('enable API'),
        default=True
    )

    # Localization
    default_timezone = models.CharField(
        _('default timezone'),
        max_length=50,
        default='UTC'
    )
    default_language = models.CharField(
        _('default language'),
        max_length=10,
        default='en'
    )
    default_currency = models.CharField(
        _('default currency'),
        max_length=3,
        default='USD'
    )

    # Date/time formats
    date_format = models.CharField(
        _('date format'),
        max_length=50,
        default='YYYY-MM-DD',
        help_text='Default date format'
    )
    time_format = models.CharField(
        _('time format'),
        max_length=50,
        default='HH:mm:ss',
        help_text='Default time format'
    )

    # Reporting settings
    fiscal_year_start_month = models.IntegerField(
        _('fiscal year start month'),
        default=1,
        help_text='Month fiscal year starts (1-12)'
    )
    fiscal_year_start_day = models.IntegerField(
        _('fiscal year start day'),
        default=1,
        help_text='Day fiscal year starts'
    )

    # Custom settings (flexible storage)
    custom_settings = models.JSONField(
        _('custom settings'),
        default=dict,
        blank=True,
        help_text='Additional custom configuration settings'
    )

    # Version tracking
    version = models.IntegerField(
        _('version'),
        default=1,
        help_text='Configuration version number'
    )
    is_active = models.BooleanField(
        _('active'),
        default=True
    )

    # Audit
    change_log = models.JSONField(
        _('change log'),
        default=list,
        blank=True,
        help_text='History of configuration changes'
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
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='updated_system_config',
        verbose_name=_('updated by')
    )

    class Meta:
        db_table = 'system_config'
        verbose_name = _('system configuration')
        verbose_name_plural = _('system configuration')

    def __str__(self):
        return f"System Configuration v{self.version}"

    def save(self, *args, **kwargs):
        """Increment version and log changes"""
        from django.utils import timezone
        import json

        if self.pk:
            # Load previous version for change tracking
            try:
                old_instance = SystemConfig.objects.get(pk=self.pk)
                changes = {}

                # Track field changes
                for field in self._meta.fields:
                    if field.name in ['updated_at', 'version', 'change_log']:
                        continue
                    old_value = getattr(old_instance, field.name)
                    new_value = getattr(self, field.name)
                    if old_value != new_value:
                        changes[field.name] = {
                            'old': str(old_value),
                            'new': str(new_value)
                        }

                # Add to change log if there are changes
                if changes:
                    change_entry = {
                        'timestamp': timezone.now().isoformat(),
                        'version': self.version,
                        'updated_by': self.updated_by.email if self.updated_by else None,
                        'changes': changes
                    }
                    self.change_log.append(change_entry)

                    # Keep only last 100 change log entries
                    if len(self.change_log) > 100:
                        self.change_log = self.change_log[-100:]

            except SystemConfig.DoesNotExist:
                pass

            # Increment version
            self.version += 1

        super().save(*args, **kwargs)

    def get_commission_rate(self, level):
        """Get commission rate for a specific level"""
        field_name = f'default_commission_level_{level}_rate'
        return getattr(self, field_name, None)

    def get_all_commission_rates(self):
        """Get all configured commission rates"""
        rates = {}
        for level in range(1, self.max_commission_levels + 1):
            rate = self.get_commission_rate(level)
            if rate is not None:
                rates[level] = rate
        return rates


class IdempotencyKey(models.Model):
    """
    Stores idempotency keys to prevent duplicate operations.

    Idempotency keys are used to ensure that critical operations (like payments,
    commission calculations, and transaction processing) are not executed multiple
    times even if the request is retried.

    Keys expire after 24 hours to prevent unbounded storage growth.

    Usage:
        1. Client sends request with 'Idempotency-Key' header
        2. Middleware checks if key exists and is not expired
        3. If exists: return cached response
        4. If not exists: process request and cache response

    Security:
        - Keys are unique and indexed for fast lookup
        - Request body is hashed to detect replay attacks with modified payloads
        - Expired keys are automatically cleaned up by scheduled task
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    key = models.CharField(
        _('idempotency key'),
        max_length=255,
        unique=True,
        db_index=True,
        help_text='Unique idempotency key from client (max 255 characters)'
    )

    request_path = models.CharField(
        _('request path'),
        max_length=500,
        help_text='API endpoint path that was requested'
    )

    request_method = models.CharField(
        _('request method'),
        max_length=10,
        help_text='HTTP method (POST, PUT, PATCH, DELETE)'
    )

    request_body_hash = models.CharField(
        _('request body hash'),
        max_length=64,
        help_text='SHA256 hash of request body for replay detection'
    )

    # Response caching
    response_status = models.IntegerField(
        _('response status'),
        help_text='HTTP status code of the cached response'
    )

    response_body = models.JSONField(
        _('response body'),
        help_text='JSON response body to return on replay'
    )

    response_headers = models.JSONField(
        _('response headers'),
        default=dict,
        blank=True,
        help_text='HTTP headers from the original response'
    )

    # Metadata
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='idempotency_keys',
        verbose_name=_('user'),
        help_text='User who made the request (if authenticated)'
    )

    ip_address = models.GenericIPAddressField(
        _('IP address'),
        null=True,
        blank=True,
        help_text='IP address of the client'
    )

    user_agent = models.CharField(
        _('user agent'),
        max_length=500,
        blank=True,
        help_text='Client user agent string'
    )

    # Timestamps
    created_at = models.DateTimeField(
        _('created at'),
        auto_now_add=True,
        db_index=True,
        help_text='When the key was first created'
    )

    expires_at = models.DateTimeField(
        _('expires at'),
        db_index=True,
        help_text='When the key expires (24 hours from creation)'
    )

    class Meta:
        db_table = 'idempotency_keys'
        verbose_name = _('idempotency key')
        verbose_name_plural = _('idempotency keys')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['key', 'expires_at'], name='idx_key_expires'),
            models.Index(fields=['created_at'], name='idx_created'),
            models.Index(fields=['user', 'created_at'], name='idx_user_created'),
        ]

    def __str__(self):
        return f"IdempotencyKey({self.key[:20]}... - {self.request_method} {self.request_path})"

    def save(self, *args, **kwargs):
        """Set expiration time if not already set"""
        if not self.expires_at:
            # Keys expire after 24 hours
            self.expires_at = timezone.now() + timedelta(hours=24)
        super().save(*args, **kwargs)

    def is_expired(self):
        """Check if the key has expired"""
        return timezone.now() > self.expires_at

    @classmethod
    def cleanup_expired(cls):
        """
        Delete all expired idempotency keys.

        This should be called periodically by a scheduled task.

        Returns:
            int: Number of keys deleted
        """
        deleted_count, _ = cls.objects.filter(
            expires_at__lt=timezone.now()
        ).delete()
        return deleted_count

    @classmethod
    def get_valid_key(cls, key):
        """
        Get a valid (non-expired) idempotency key.

        Args:
            key (str): The idempotency key to look up

        Returns:
            IdempotencyKey or None: The key if valid, None if expired or not found
        """
        try:
            idem_key = cls.objects.get(
                key=key,
                expires_at__gt=timezone.now()
            )
            return idem_key
        except cls.DoesNotExist:
            return None
