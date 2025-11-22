"""
Admin configuration for Reports app
"""

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.urls import reverse
from .models import FactAgentPerformanceDaily, FactAgentPerformanceMonthly


@admin.register(FactAgentPerformanceDaily)
class FactAgentPerformanceDailyAdmin(admin.ModelAdmin):
    """Admin for FactAgentPerformanceDaily model"""

    list_display = (
        'agent_code',
        'date',
        'total_sales_display',
        'total_commissions_display',
        'sales_count',
        'total_referrals',
        'conversion_rate_display',
        'is_active_day',
        'calculated_at',
    )

    list_filter = (
        'date',
        'year',
        'month',
        'quarter',
        'agent_tier_level',
        'is_active_day',
        'calculated_at',
    )

    search_fields = (
        'agent_code',
        'agent__email',
    )

    autocomplete_fields = ('agent',)

    ordering = ('-date', 'agent_code')

    list_per_page = 50

    date_hierarchy = 'date'

    readonly_fields = (
        'year',
        'month',
        'quarter',
        'week',
        'day_of_week',
        'day_of_month',
        'day_of_year',
        'agent_code',
        'calculated_at',
        'data_quality_score',
    )

    fieldsets = (
        (_('Date Dimension'), {
            'fields': (
                'date',
                'year',
                'month',
                'quarter',
                'week',
                'day_of_week',
                'day_of_month',
                'day_of_year',
            )
        }),
        (_('Agent Dimension'), {
            'fields': (
                'agent',
                'agent_code',
                'agent_tier_level',
            )
        }),
        (_('Sales Metrics'), {
            'fields': (
                'total_sales',
                'sales_count',
                'average_sale_amount',
            )
        }),
        (_('Commission Metrics'), {
            'fields': (
                'total_commissions',
                'level_1_commissions',
                'level_2_commissions',
                'level_3_commissions',
                'pending_commissions',
                'paid_commissions',
            )
        }),
        (_('Referral Metrics'), {
            'fields': (
                'total_referrals',
                'new_referrals',
                'converted_referrals',
                'conversion_rate',
            ),
            'classes': ('collapse',)
        }),
        (_('Click Tracking'), {
            'fields': (
                'referral_clicks',
                'unique_clicks',
                'click_to_conversion_rate',
            ),
            'classes': ('collapse',)
        }),
        (_('Customer Metrics'), {
            'fields': (
                'active_customers',
                'new_customers',
                'total_customers',
                'customer_retention_rate',
            ),
            'classes': ('collapse',)
        }),
        (_('Subscription Metrics'), {
            'fields': (
                'active_subscriptions',
                'new_subscriptions',
                'cancelled_subscriptions',
                'subscription_revenue',
            ),
            'classes': ('collapse',)
        }),
        (_('Network Metrics'), {
            'fields': (
                'total_downline_agents',
                'active_downline_agents',
                'downline_sales',
                'downline_commissions',
            ),
            'classes': ('collapse',)
        }),
        (_('Growth Metrics'), {
            'fields': (
                'sales_growth_rate',
                'commission_growth_rate',
                'customer_growth_rate',
            ),
            'classes': ('collapse',)
        }),
        (_('Cumulative Metrics'), {
            'fields': (
                'lifetime_sales',
                'lifetime_commissions',
                'lifetime_customers',
            ),
            'classes': ('collapse',)
        }),
        (_('Performance Ranking'), {
            'fields': (
                'daily_rank',
                'monthly_rank',
            ),
            'classes': ('collapse',)
        }),
        (_('Quality Metrics'), {
            'fields': (
                'average_customer_lifetime_value',
                'testimonials_count',
                'average_customer_rating',
            ),
            'classes': ('collapse',)
        }),
        (_('Activity Metrics'), {
            'fields': (
                'is_active_day',
                'days_since_last_sale',
                'days_since_last_referral',
            ),
            'classes': ('collapse',)
        }),
        (_('Metadata'), {
            'fields': (
                'currency',
                'calculated_at',
                'data_quality_score',
                'metadata',
            ),
            'classes': ('collapse',)
        }),
    )

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related('agent')

    @admin.display(description='Total Sales', ordering='total_sales')
    def total_sales_display(self, obj):
        """Display total sales"""
        return format_html('<strong>{} {}</strong>', obj.currency, obj.total_sales)

    @admin.display(description='Total Commissions', ordering='total_commissions')
    def total_commissions_display(self, obj):
        """Display total commissions"""
        return format_html('<strong>{} {}</strong>', obj.currency, obj.total_commissions)

    @admin.display(description='Conversion Rate', ordering='conversion_rate')
    def conversion_rate_display(self, obj):
        """Display conversion rate"""
        return format_html('<strong>{:.2f}%</strong>', obj.conversion_rate)


@admin.register(FactAgentPerformanceMonthly)
class FactAgentPerformanceMonthlyAdmin(admin.ModelAdmin):
    """Admin for FactAgentPerformanceMonthly model"""

    list_display = (
        'agent_code',
        'year_month_display',
        'total_sales_display',
        'total_commissions_display',
        'total_referrals',
        'total_customers',
        'active_days',
        'monthly_rank',
        'calculated_at',
    )

    list_filter = (
        'year',
        'month',
        'calculated_at',
    )

    search_fields = (
        'agent_code',
        'agent__email',
    )

    autocomplete_fields = ('agent',)

    ordering = ('-year', '-month', 'agent_code')

    list_per_page = 50

    readonly_fields = (
        'agent_code',
        'calculated_at',
    )

    fieldsets = (
        (_('Period'), {
            'fields': (
                'year',
                'month',
                'month_start_date',
                'month_end_date',
            )
        }),
        (_('Agent'), {
            'fields': (
                'agent',
                'agent_code',
            )
        }),
        (_('Aggregated Metrics'), {
            'fields': (
                'total_sales',
                'total_commissions',
                'total_referrals',
                'total_customers',
                'active_days',
            )
        }),
        (_('Average Metrics'), {
            'fields': (
                'average_daily_sales',
                'average_daily_commissions',
            )
        }),
        (_('Performance'), {
            'fields': (
                'monthly_rank',
            )
        }),
        (_('Metadata'), {
            'fields': (
                'currency',
                'calculated_at',
            ),
            'classes': ('collapse',)
        }),
    )

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related('agent')

    @admin.display(description='Period', ordering='year')
    def year_month_display(self, obj):
        """Display year-month"""
        return f"{obj.year}-{obj.month:02d}"

    @admin.display(description='Total Sales', ordering='total_sales')
    def total_sales_display(self, obj):
        """Display total sales"""
        return format_html('<strong>{} {}</strong>', obj.currency, obj.total_sales)

    @admin.display(description='Total Commissions', ordering='total_commissions')
    def total_commissions_display(self, obj):
        """Display total commissions"""
        return format_html('<strong>{} {}</strong>', obj.currency, obj.total_commissions)
