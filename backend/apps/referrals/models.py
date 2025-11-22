"""
Referral tracking models for ReAnalytics & Consulting
"""

import uuid
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _


class ReferralClick(models.Model):
    """
    Track clicks on agent referral links for conversion analysis.
    Monitors referral link performance and conversion tracking.
    """

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('converted', 'Converted'),
        ('expired', 'Expired'),
        ('invalid', 'Invalid'),
    ]

    DEVICE_TYPE_CHOICES = [
        ('desktop', 'Desktop'),
        ('mobile', 'Mobile'),
        ('tablet', 'Tablet'),
        ('unknown', 'Unknown'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    click_id = models.CharField(
        _('click ID'),
        max_length=100,
        unique=True,
        db_index=True,
        help_text='Unique identifier for this click event'
    )

    # Agent relationship
    agent = models.ForeignKey(
        'agents.Agent',
        on_delete=models.CASCADE,
        related_name='referral_clicks',
        verbose_name=_('agent'),
        db_index=True
    )

    # Tracking data
    ip_address = models.GenericIPAddressField(
        _('IP address'),
        null=True,
        blank=True,
        help_text='Visitor IP address'
    )
    user_agent = models.TextField(
        _('user agent'),
        blank=True,
        help_text='Browser user agent string'
    )
    referrer = models.TextField(
        _('referrer'),
        blank=True,
        help_text='HTTP referrer URL'
    )

    # Device information
    device_type = models.CharField(
        _('device type'),
        max_length=20,
        choices=DEVICE_TYPE_CHOICES,
        default='unknown'
    )
    browser = models.CharField(
        _('browser'),
        max_length=100,
        blank=True
    )
    browser_version = models.CharField(
        _('browser version'),
        max_length=50,
        blank=True
    )
    operating_system = models.CharField(
        _('operating system'),
        max_length=100,
        blank=True
    )
    os_version = models.CharField(
        _('OS version'),
        max_length=50,
        blank=True
    )

    # Geographic data
    country_code = models.CharField(
        _('country code'),
        max_length=2,
        blank=True,
        db_index=True
    )
    country_name = models.CharField(
        _('country name'),
        max_length=100,
        blank=True
    )
    region = models.CharField(
        _('region'),
        max_length=100,
        blank=True
    )
    city = models.CharField(
        _('city'),
        max_length=100,
        blank=True,
        db_index=True
    )
    postal_code = models.CharField(
        _('postal code'),
        max_length=20,
        blank=True
    )
    latitude = models.DecimalField(
        _('latitude'),
        max_digits=10,
        decimal_places=8,
        null=True,
        blank=True
    )
    longitude = models.DecimalField(
        _('longitude'),
        max_digits=11,
        decimal_places=8,
        null=True,
        blank=True
    )
    timezone = models.CharField(
        _('timezone'),
        max_length=50,
        blank=True
    )

    # UTM parameters
    utm_source = models.CharField(
        _('UTM source'),
        max_length=100,
        blank=True,
        db_index=True
    )
    utm_medium = models.CharField(
        _('UTM medium'),
        max_length=100,
        blank=True
    )
    utm_campaign = models.CharField(
        _('UTM campaign'),
        max_length=100,
        blank=True,
        db_index=True
    )
    utm_term = models.CharField(
        _('UTM term'),
        max_length=100,
        blank=True
    )
    utm_content = models.CharField(
        _('UTM content'),
        max_length=100,
        blank=True
    )

    # Landing page
    landing_page_url = models.TextField(
        _('landing page URL'),
        blank=True,
        help_text='Page where visitor landed after click'
    )
    landing_page_title = models.CharField(
        _('landing page title'),
        max_length=255,
        blank=True
    )

    # Conversion tracking
    converted = models.BooleanField(
        _('converted'),
        default=False,
        db_index=True,
        help_text='Did this click result in a customer signup/purchase?'
    )
    converted_at = models.DateTimeField(
        _('converted at'),
        null=True,
        blank=True,
        db_index=True
    )
    customer = models.ForeignKey(
        'customers.Customer',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='referral_clicks',
        verbose_name=_('customer'),
        help_text='Customer created from this referral'
    )
    transaction = models.ForeignKey(
        'transactions.Transaction',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='referral_clicks',
        verbose_name=_('transaction'),
        help_text='First transaction from this referral'
    )
    conversion_value = models.DecimalField(
        _('conversion value'),
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Value of first transaction from this referral'
    )

    # Status
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        db_index=True
    )

    # Session tracking
    session_id = models.CharField(
        _('session ID'),
        max_length=255,
        blank=True,
        help_text='Browser session identifier'
    )
    is_unique_visitor = models.BooleanField(
        _('unique visitor'),
        default=True,
        help_text='First time visitor from this IP in last 24 hours'
    )
    is_bot = models.BooleanField(
        _('is bot'),
        default=False,
        help_text='Detected as bot/crawler'
    )

    # Timing
    time_to_conversion_seconds = models.IntegerField(
        _('time to conversion (seconds)'),
        null=True,
        blank=True,
        help_text='Time between click and conversion'
    )
    expires_at = models.DateTimeField(
        _('expires at'),
        null=True,
        blank=True,
        help_text='When this referral link attribution expires'
    )

    # A/B testing
    ab_test_variant = models.CharField(
        _('A/B test variant'),
        max_length=50,
        blank=True,
        help_text='A/B test variant identifier'
    )

    # Metadata
    metadata = models.JSONField(
        _('metadata'),
        default=dict,
        blank=True,
        help_text='Additional flexible tracking data'
    )

    # Timestamps
    clicked_at = models.DateTimeField(
        _('clicked at'),
        auto_now_add=True,
        db_index=True
    )
    updated_at = models.DateTimeField(
        _('updated at'),
        auto_now=True
    )

    class Meta:
        db_table = 'referral_clicks'
        verbose_name = _('referral click')
        verbose_name_plural = _('referral clicks')
        indexes = [
            models.Index(fields=['click_id']),
            models.Index(fields=['agent']),
            models.Index(fields=['ip_address']),
            models.Index(fields=['converted']),
            models.Index(fields=['status']),
            models.Index(fields=['clicked_at']),
            models.Index(fields=['country_code']),
            models.Index(fields=['city']),
            models.Index(fields=['utm_source']),
            models.Index(fields=['utm_campaign']),
            models.Index(fields=['agent', 'converted']),
            models.Index(fields=['agent', 'clicked_at']),
            models.Index(fields=['converted_at']),
        ]
        ordering = ['-clicked_at']

    def __str__(self):
        return f"{self.click_id} - {self.agent.agent_code} - {self.clicked_at.strftime('%Y-%m-%d %H:%M')}"

    def mark_converted(self, customer, transaction=None):
        """
        Mark this click as converted with customer and optional transaction.
        """
        from django.utils import timezone

        self.converted = True
        self.converted_at = timezone.now()
        self.customer = customer
        self.status = 'converted'

        if transaction:
            self.transaction = transaction
            self.conversion_value = transaction.total_amount

        # Calculate time to conversion
        time_diff = self.converted_at - self.clicked_at
        self.time_to_conversion_seconds = int(time_diff.total_seconds())

        self.save()

    def is_expired(self):
        """Check if referral attribution has expired"""
        from django.utils import timezone

        if not self.expires_at:
            return False
        return timezone.now() > self.expires_at

    @property
    def conversion_rate_display(self):
        """Display conversion status"""
        return 'Converted' if self.converted else 'Not Converted'


class ReferralLinkPerformance(models.Model):
    """
    Aggregated performance metrics for agent referral links.
    Updated periodically via background tasks.
    """

    id = models.AutoField(primary_key=True)
    agent = models.ForeignKey(
        'agents.Agent',
        on_delete=models.CASCADE,
        related_name='link_performance',
        verbose_name=_('agent')
    )

    # Time period
    period_start = models.DateTimeField(
        _('period start'),
        db_index=True
    )
    period_end = models.DateTimeField(
        _('period end'),
        db_index=True
    )
    period_type = models.CharField(
        _('period type'),
        max_length=20,
        choices=[
            ('daily', 'Daily'),
            ('weekly', 'Weekly'),
            ('monthly', 'Monthly'),
            ('all_time', 'All Time'),
        ],
        default='daily',
        db_index=True
    )

    # Click metrics
    total_clicks = models.IntegerField(
        _('total clicks'),
        default=0
    )
    unique_clicks = models.IntegerField(
        _('unique clicks'),
        default=0
    )
    bot_clicks = models.IntegerField(
        _('bot clicks'),
        default=0
    )

    # Conversion metrics
    total_conversions = models.IntegerField(
        _('total conversions'),
        default=0
    )
    conversion_rate = models.DecimalField(
        _('conversion rate'),
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text='Percentage (0-100)'
    )
    total_conversion_value = models.DecimalField(
        _('total conversion value'),
        max_digits=12,
        decimal_places=2,
        default=0
    )
    average_conversion_value = models.DecimalField(
        _('average conversion value'),
        max_digits=10,
        decimal_places=2,
        default=0
    )

    # Timing metrics
    average_time_to_conversion_seconds = models.IntegerField(
        _('average time to conversion (seconds)'),
        null=True,
        blank=True
    )

    # Geographic breakdown
    top_countries = models.JSONField(
        _('top countries'),
        default=dict,
        blank=True,
        help_text='Top countries by click count'
    )
    top_cities = models.JSONField(
        _('top cities'),
        default=dict,
        blank=True,
        help_text='Top cities by click count'
    )

    # UTM breakdown
    top_utm_sources = models.JSONField(
        _('top UTM sources'),
        default=dict,
        blank=True
    )
    top_utm_campaigns = models.JSONField(
        _('top UTM campaigns'),
        default=dict,
        blank=True
    )

    # Device breakdown
    device_breakdown = models.JSONField(
        _('device breakdown'),
        default=dict,
        blank=True,
        help_text='Click counts by device type'
    )

    # Timestamps
    calculated_at = models.DateTimeField(
        _('calculated at'),
        auto_now=True
    )

    class Meta:
        db_table = 'referral_link_performance'
        verbose_name = _('referral link performance')
        verbose_name_plural = _('referral link performance metrics')
        unique_together = [['agent', 'period_start', 'period_type']]
        indexes = [
            models.Index(fields=['agent']),
            models.Index(fields=['period_start', 'period_end']),
            models.Index(fields=['period_type']),
            models.Index(fields=['agent', 'period_type']),
        ]
        ordering = ['-period_start']

    def __str__(self):
        return f"{self.agent.agent_code} - {self.period_type} - {self.period_start.strftime('%Y-%m-%d')}"

    def recalculate(self):
        """Recalculate metrics from ReferralClick data"""
        from django.db.models import Count, Avg, Sum, Q

        clicks = ReferralClick.objects.filter(
            agent=self.agent,
            clicked_at__gte=self.period_start,
            clicked_at__lt=self.period_end
        )

        # Click metrics
        self.total_clicks = clicks.count()
        self.unique_clicks = clicks.filter(is_unique_visitor=True).count()
        self.bot_clicks = clicks.filter(is_bot=True).count()

        # Conversion metrics
        converted_clicks = clicks.filter(converted=True)
        self.total_conversions = converted_clicks.count()

        if self.total_clicks > 0:
            self.conversion_rate = (self.total_conversions / self.total_clicks) * 100
        else:
            self.conversion_rate = 0

        conversion_stats = converted_clicks.aggregate(
            total_value=Sum('conversion_value'),
            avg_value=Avg('conversion_value'),
            avg_time=Avg('time_to_conversion_seconds')
        )

        self.total_conversion_value = conversion_stats['total_value'] or 0
        self.average_conversion_value = conversion_stats['avg_value'] or 0
        self.average_time_to_conversion_seconds = conversion_stats['avg_time']

        # Top countries
        country_stats = clicks.values('country_name').annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        self.top_countries = {stat['country_name']: stat['count'] for stat in country_stats if stat['country_name']}

        # Top cities
        city_stats = clicks.values('city').annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        self.top_cities = {stat['city']: stat['count'] for stat in city_stats if stat['city']}

        # Device breakdown
        device_stats = clicks.values('device_type').annotate(
            count=Count('id')
        )
        self.device_breakdown = {stat['device_type']: stat['count'] for stat in device_stats}

        self.save()
