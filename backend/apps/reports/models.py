"""
Reporting and analytics models for ReAnalytics & Consulting
"""

import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _


class FactAgentPerformanceDaily(models.Model):
    """
    Daily aggregated performance metrics for agents (Fact table for data warehouse).
    Pre-calculated daily metrics for fast reporting and analytics.
    Updated via scheduled tasks/ETL processes.
    """

    id = models.AutoField(primary_key=True)

    # Date dimension
    date = models.DateField(
        _('date'),
        db_index=True,
        help_text='Date of this performance snapshot'
    )
    year = models.IntegerField(
        _('year'),
        db_index=True,
        help_text='Year extracted from date for easy filtering'
    )
    month = models.IntegerField(
        _('month'),
        db_index=True,
        help_text='Month (1-12)'
    )
    quarter = models.IntegerField(
        _('quarter'),
        db_index=True,
        help_text='Quarter (1-4)'
    )
    week = models.IntegerField(
        _('week'),
        help_text='ISO week number'
    )
    day_of_week = models.IntegerField(
        _('day of week'),
        help_text='Day of week (0=Monday, 6=Sunday)'
    )
    day_of_month = models.IntegerField(
        _('day of month'),
        help_text='Day of month (1-31)'
    )
    day_of_year = models.IntegerField(
        _('day of year'),
        help_text='Day of year (1-366)'
    )

    # Agent dimension
    agent = models.ForeignKey(
        'agents.Agent',
        on_delete=models.CASCADE,
        related_name='daily_performance',
        verbose_name=_('agent'),
        db_index=True
    )
    agent_code = models.CharField(
        _('agent code'),
        max_length=20,
        db_index=True,
        help_text='Denormalized agent code for faster querying'
    )
    agent_tier_level = models.IntegerField(
        _('agent tier level'),
        default=1,
        help_text='Agent tier level at this date'
    )

    # Sales metrics
    total_sales = models.DecimalField(
        _('total sales'),
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text='Total sales amount for the day'
    )
    sales_count = models.IntegerField(
        _('sales count'),
        default=0,
        help_text='Number of sales transactions'
    )
    average_sale_amount = models.DecimalField(
        _('average sale amount'),
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text='Average transaction value'
    )

    # Commission metrics
    total_commissions = models.DecimalField(
        _('total commissions'),
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text='Total commissions earned for the day'
    )
    level_1_commissions = models.DecimalField(
        _('level 1 commissions'),
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text='Commissions from direct referrals (L1)'
    )
    level_2_commissions = models.DecimalField(
        _('level 2 commissions'),
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text='Commissions from second-level referrals (L2)'
    )
    level_3_commissions = models.DecimalField(
        _('level 3 commissions'),
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text='Commissions from third-level referrals (L3)'
    )
    pending_commissions = models.DecimalField(
        _('pending commissions'),
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text='Commissions not yet approved'
    )
    paid_commissions = models.DecimalField(
        _('paid commissions'),
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text='Commissions paid out on this day'
    )

    # Referral metrics
    total_referrals = models.IntegerField(
        _('total referrals'),
        default=0,
        help_text='Total number of referrals made'
    )
    new_referrals = models.IntegerField(
        _('new referrals'),
        default=0,
        help_text='New referrals acquired on this day'
    )
    converted_referrals = models.IntegerField(
        _('converted referrals'),
        default=0,
        help_text='Referrals that converted to customers'
    )
    conversion_rate = models.DecimalField(
        _('conversion rate'),
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text='Conversion rate percentage (0-100)'
    )

    # Click tracking metrics
    referral_clicks = models.IntegerField(
        _('referral clicks'),
        default=0,
        help_text='Number of referral link clicks'
    )
    unique_clicks = models.IntegerField(
        _('unique clicks'),
        default=0,
        help_text='Unique visitors clicking referral link'
    )
    click_to_conversion_rate = models.DecimalField(
        _('click to conversion rate'),
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text='Percentage of clicks that converted'
    )

    # Customer metrics
    active_customers = models.IntegerField(
        _('active customers'),
        default=0,
        help_text='Number of active customers as of this date'
    )
    new_customers = models.IntegerField(
        _('new customers'),
        default=0,
        help_text='New customers acquired on this day'
    )
    total_customers = models.IntegerField(
        _('total customers'),
        default=0,
        help_text='Cumulative total customers'
    )
    customer_retention_rate = models.DecimalField(
        _('customer retention rate'),
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text='Percentage of customers retained'
    )

    # Subscription metrics
    active_subscriptions = models.IntegerField(
        _('active subscriptions'),
        default=0,
        help_text='Number of active subscriptions'
    )
    new_subscriptions = models.IntegerField(
        _('new subscriptions'),
        default=0,
        help_text='New subscriptions started on this day'
    )
    cancelled_subscriptions = models.IntegerField(
        _('cancelled subscriptions'),
        default=0,
        help_text='Subscriptions cancelled on this day'
    )
    subscription_revenue = models.DecimalField(
        _('subscription revenue'),
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text='Revenue from subscriptions'
    )

    # Network metrics (downline performance)
    total_downline_agents = models.IntegerField(
        _('total downline agents'),
        default=0,
        help_text='Total agents in downline network'
    )
    active_downline_agents = models.IntegerField(
        _('active downline agents'),
        default=0,
        help_text='Active agents in downline network'
    )
    downline_sales = models.DecimalField(
        _('downline sales'),
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text='Total sales from downline agents'
    )
    downline_commissions = models.DecimalField(
        _('downline commissions'),
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text='Total commissions earned from downline'
    )

    # Growth metrics (compared to previous period)
    sales_growth_rate = models.DecimalField(
        _('sales growth rate'),
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Sales growth percentage vs previous day'
    )
    commission_growth_rate = models.DecimalField(
        _('commission growth rate'),
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Commission growth percentage vs previous day'
    )
    customer_growth_rate = models.DecimalField(
        _('customer growth rate'),
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Customer growth percentage vs previous day'
    )

    # Cumulative metrics
    lifetime_sales = models.DecimalField(
        _('lifetime sales'),
        max_digits=14,
        decimal_places=2,
        default=0,
        help_text='Total sales since agent joined'
    )
    lifetime_commissions = models.DecimalField(
        _('lifetime commissions'),
        max_digits=14,
        decimal_places=2,
        default=0,
        help_text='Total commissions earned since agent joined'
    )
    lifetime_customers = models.IntegerField(
        _('lifetime customers'),
        default=0,
        help_text='Total customers referred since agent joined'
    )

    # Ranking/Performance
    daily_rank = models.IntegerField(
        _('daily rank'),
        null=True,
        blank=True,
        help_text='Agent rank by performance for this day'
    )
    monthly_rank = models.IntegerField(
        _('monthly rank'),
        null=True,
        blank=True,
        help_text='Agent rank by performance for this month'
    )

    # Quality metrics
    average_customer_lifetime_value = models.DecimalField(
        _('average customer lifetime value'),
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text='Average CLV of customers'
    )
    testimonials_count = models.IntegerField(
        _('testimonials count'),
        default=0,
        help_text='Number of testimonials from referred customers'
    )
    average_customer_rating = models.DecimalField(
        _('average customer rating'),
        max_digits=3,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Average satisfaction rating (1-5)'
    )

    # Activity metrics
    is_active_day = models.BooleanField(
        _('active day'),
        default=False,
        help_text='Did agent have any activity on this day?'
    )
    days_since_last_sale = models.IntegerField(
        _('days since last sale'),
        default=0,
        help_text='Number of days since last sale'
    )
    days_since_last_referral = models.IntegerField(
        _('days since last referral'),
        default=0,
        help_text='Number of days since last referral'
    )

    # Currency
    currency = models.CharField(
        _('currency'),
        max_length=3,
        default='USD',
        help_text='Currency code for monetary values'
    )

    # ETL metadata
    calculated_at = models.DateTimeField(
        _('calculated at'),
        auto_now=True,
        help_text='When this record was last calculated/updated'
    )
    data_quality_score = models.DecimalField(
        _('data quality score'),
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Data completeness/quality score (0-100)'
    )

    # Additional metadata
    metadata = models.JSONField(
        _('metadata'),
        default=dict,
        blank=True,
        help_text='Additional metrics and dimensional data'
    )

    class Meta:
        db_table = 'fact_agent_performance_daily'
        verbose_name = _('agent daily performance')
        verbose_name_plural = _('agent daily performance facts')
        unique_together = [['agent', 'date']]
        indexes = [
            models.Index(fields=['date']),
            models.Index(fields=['agent']),
            models.Index(fields=['agent_code']),
            models.Index(fields=['year', 'month']),
            models.Index(fields=['year', 'quarter']),
            models.Index(fields=['agent', 'date']),
            models.Index(fields=['date', 'total_sales']),
            models.Index(fields=['date', 'total_commissions']),
            models.Index(fields=['is_active_day']),
        ]
        ordering = ['-date', 'agent_code']

    def __str__(self):
        return f"{self.agent_code} - {self.date} - Sales: {self.total_sales} - Commissions: {self.total_commissions}"

    def save(self, *args, **kwargs):
        """Auto-populate date dimensions"""
        if self.date:
            self.year = self.date.year
            self.month = self.date.month
            self.quarter = (self.date.month - 1) // 3 + 1
            self.week = self.date.isocalendar()[1]
            self.day_of_week = self.date.weekday()
            self.day_of_month = self.date.day
            self.day_of_year = self.date.timetuple().tm_yday

        # Denormalize agent code for faster queries
        if self.agent and not self.agent_code:
            self.agent_code = self.agent.agent_code

        # Calculate averages
        if self.sales_count > 0:
            self.average_sale_amount = self.total_sales / self.sales_count
        else:
            self.average_sale_amount = 0

        # Calculate conversion rates
        if self.referral_clicks > 0:
            self.click_to_conversion_rate = (self.converted_referrals / self.referral_clicks) * 100
        else:
            self.click_to_conversion_rate = 0

        if self.total_referrals > 0:
            self.conversion_rate = (self.converted_referrals / self.total_referrals) * 100
        else:
            self.conversion_rate = 0

        # Determine if active day
        self.is_active_day = (
            self.sales_count > 0 or
            self.new_referrals > 0 or
            self.referral_clicks > 0
        )

        super().save(*args, **kwargs)

    @classmethod
    def get_or_create_for_date(cls, agent, date):
        """Get or create performance record for agent and date"""
        obj, created = cls.objects.get_or_create(
            agent=agent,
            date=date,
            defaults={
                'agent_code': agent.agent_code,
                'agent_tier_level': agent.tier_level,
            }
        )
        return obj, created

    def calculate_growth_rates(self):
        """Calculate growth rates compared to previous day"""
        import datetime

        previous_date = self.date - datetime.timedelta(days=1)
        try:
            previous = FactAgentPerformanceDaily.objects.get(
                agent=self.agent,
                date=previous_date
            )

            # Sales growth
            if previous.total_sales > 0:
                self.sales_growth_rate = (
                    (self.total_sales - previous.total_sales) / previous.total_sales
                ) * 100
            else:
                self.sales_growth_rate = 100 if self.total_sales > 0 else 0

            # Commission growth
            if previous.total_commissions > 0:
                self.commission_growth_rate = (
                    (self.total_commissions - previous.total_commissions) / previous.total_commissions
                ) * 100
            else:
                self.commission_growth_rate = 100 if self.total_commissions > 0 else 0

            # Customer growth
            if previous.total_customers > 0:
                self.customer_growth_rate = (
                    (self.total_customers - previous.total_customers) / previous.total_customers
                ) * 100
            else:
                self.customer_growth_rate = 100 if self.total_customers > 0 else 0

            self.save()

        except FactAgentPerformanceDaily.DoesNotExist:
            # No previous day data, can't calculate growth
            pass


class FactAgentPerformanceMonthly(models.Model):
    """
    Monthly aggregated performance metrics for agents.
    Rolled up from daily facts for month-level reporting.
    """

    id = models.AutoField(primary_key=True)

    # Date dimension
    year = models.IntegerField(
        _('year'),
        db_index=True
    )
    month = models.IntegerField(
        _('month'),
        db_index=True,
        help_text='Month (1-12)'
    )
    month_start_date = models.DateField(
        _('month start date'),
        help_text='First day of the month'
    )
    month_end_date = models.DateField(
        _('month end date'),
        help_text='Last day of the month'
    )

    # Agent dimension
    agent = models.ForeignKey(
        'agents.Agent',
        on_delete=models.CASCADE,
        related_name='monthly_performance',
        verbose_name=_('agent'),
        db_index=True
    )
    agent_code = models.CharField(
        _('agent code'),
        max_length=20,
        db_index=True
    )

    # Aggregated metrics (sum of daily metrics)
    total_sales = models.DecimalField(
        _('total sales'),
        max_digits=14,
        decimal_places=2,
        default=0
    )
    total_commissions = models.DecimalField(
        _('total commissions'),
        max_digits=14,
        decimal_places=2,
        default=0
    )
    total_referrals = models.IntegerField(
        _('total referrals'),
        default=0
    )
    total_customers = models.IntegerField(
        _('total customers'),
        default=0
    )
    active_days = models.IntegerField(
        _('active days'),
        default=0,
        help_text='Number of days with activity'
    )

    # Average metrics
    average_daily_sales = models.DecimalField(
        _('average daily sales'),
        max_digits=12,
        decimal_places=2,
        default=0
    )
    average_daily_commissions = models.DecimalField(
        _('average daily commissions'),
        max_digits=12,
        decimal_places=2,
        default=0
    )

    # Ranking
    monthly_rank = models.IntegerField(
        _('monthly rank'),
        null=True,
        blank=True
    )

    # Currency
    currency = models.CharField(
        _('currency'),
        max_length=3,
        default='USD'
    )

    # Metadata
    calculated_at = models.DateTimeField(
        _('calculated at'),
        auto_now=True
    )

    class Meta:
        db_table = 'fact_agent_performance_monthly'
        verbose_name = _('agent monthly performance')
        verbose_name_plural = _('agent monthly performance facts')
        unique_together = [['agent', 'year', 'month']]
        indexes = [
            models.Index(fields=['year', 'month']),
            models.Index(fields=['agent']),
            models.Index(fields=['agent_code']),
        ]
        ordering = ['-year', '-month', 'agent_code']

    def __str__(self):
        return f"{self.agent_code} - {self.year}-{self.month:02d}"
