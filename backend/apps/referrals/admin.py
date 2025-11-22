"""
Admin configuration for Referrals app
"""

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.urls import reverse
from .models import ReferralClick, ReferralLinkPerformance


@admin.register(ReferralClick)
class ReferralClickAdmin(admin.ModelAdmin):
    """Admin for ReferralClick model"""

    list_display = (
        'click_id',
        'agent_display',
        'converted_badge',
        'status_badge',
        'country_code',
        'city',
        'device_type',
        'clicked_at',
    )

    list_filter = (
        'converted',
        'status',
        'device_type',
        'is_unique_visitor',
        'is_bot',
        'country_code',
        'clicked_at',
        'converted_at',
    )

    search_fields = (
        'click_id',
        'agent__agent_code',
        'agent__email',
        'ip_address',
        'country_name',
        'city',
        'utm_source',
        'utm_campaign',
    )

    autocomplete_fields = (
        'agent',
        'customer',
        'transaction',
    )

    ordering = ('-clicked_at',)

    list_per_page = 50

    date_hierarchy = 'clicked_at'

    readonly_fields = (
        'id',
        'click_id',
        'clicked_at',
        'updated_at',
        'converted_at',
        'time_to_conversion_seconds',
    )

    fieldsets = (
        (_('Click Information'), {
            'fields': (
                'click_id',
                'agent',
                'clicked_at',
            )
        }),
        (_('Tracking Data'), {
            'fields': (
                'ip_address',
                'user_agent',
                'referrer',
                'session_id',
                'is_unique_visitor',
                'is_bot',
            )
        }),
        (_('Device Information'), {
            'fields': (
                'device_type',
                'browser',
                'browser_version',
                'operating_system',
                'os_version',
            ),
            'classes': ('collapse',)
        }),
        (_('Geographic Data'), {
            'fields': (
                'country_code',
                'country_name',
                'region',
                'city',
                'postal_code',
                'latitude',
                'longitude',
                'timezone',
            ),
            'classes': ('collapse',)
        }),
        (_('UTM Parameters'), {
            'fields': (
                'utm_source',
                'utm_medium',
                'utm_campaign',
                'utm_term',
                'utm_content',
            )
        }),
        (_('Landing Page'), {
            'fields': (
                'landing_page_url',
                'landing_page_title',
            ),
            'classes': ('collapse',)
        }),
        (_('Conversion Tracking'), {
            'fields': (
                'converted',
                'converted_at',
                'customer',
                'transaction',
                'conversion_value',
                'time_to_conversion_seconds',
                'status',
            )
        }),
        (_('Additional'), {
            'fields': (
                'expires_at',
                'ab_test_variant',
                'metadata',
                'updated_at',
            ),
            'classes': ('collapse',)
        }),
    )

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related('agent', 'customer', 'transaction')

    @admin.display(description='Agent', ordering='agent')
    def agent_display(self, obj):
        """Display agent"""
        url = reverse('admin:agents_agent_change', args=[obj.agent.pk])
        return format_html('<a href="{}">{}</a>', url, obj.agent.agent_code)

    @admin.display(description='Converted', boolean=True)
    def converted_badge(self, obj):
        """Display converted status"""
        return obj.converted

    @admin.display(description='Status')
    def status_badge(self, obj):
        """Display status with color coding"""
        colors = {
            'pending': 'orange',
            'converted': 'green',
            'expired': 'gray',
            'invalid': 'red',
        }
        color = colors.get(obj.status, 'black')
        return format_html(
            '<span style="color: {};">{}</span>',
            color,
            obj.get_status_display()
        )


@admin.register(ReferralLinkPerformance)
class ReferralLinkPerformanceAdmin(admin.ModelAdmin):
    """Admin for ReferralLinkPerformance model"""

    list_display = (
        'agent_display',
        'period_type',
        'period_start',
        'period_end',
        'total_clicks',
        'total_conversions',
        'conversion_rate_display',
        'total_conversion_value',
        'calculated_at',
    )

    list_filter = (
        'period_type',
        'period_start',
        'calculated_at',
    )

    search_fields = (
        'agent__agent_code',
        'agent__email',
    )

    autocomplete_fields = ('agent',)

    ordering = ('-period_start',)

    list_per_page = 50

    date_hierarchy = 'period_start'

    readonly_fields = (
        'calculated_at',
        'average_time_to_conversion_seconds',
    )

    fieldsets = (
        (_('Performance Period'), {
            'fields': (
                'agent',
                'period_type',
                'period_start',
                'period_end',
                'calculated_at',
            )
        }),
        (_('Click Metrics'), {
            'fields': (
                'total_clicks',
                'unique_clicks',
                'bot_clicks',
            )
        }),
        (_('Conversion Metrics'), {
            'fields': (
                'total_conversions',
                'conversion_rate',
                'total_conversion_value',
                'average_conversion_value',
            )
        }),
        (_('Timing'), {
            'fields': (
                'average_time_to_conversion_seconds',
            ),
            'classes': ('collapse',)
        }),
        (_('Geographic Breakdown'), {
            'fields': (
                'top_countries',
                'top_cities',
            ),
            'classes': ('collapse',)
        }),
        (_('UTM Breakdown'), {
            'fields': (
                'top_utm_sources',
                'top_utm_campaigns',
            ),
            'classes': ('collapse',)
        }),
        (_('Device Breakdown'), {
            'fields': (
                'device_breakdown',
            ),
            'classes': ('collapse',)
        }),
    )

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related('agent')

    @admin.display(description='Agent', ordering='agent')
    def agent_display(self, obj):
        """Display agent"""
        url = reverse('admin:agents_agent_change', args=[obj.agent.pk])
        return format_html('<a href="{}">{}</a>', url, obj.agent.agent_code)

    @admin.display(description='Conversion Rate', ordering='conversion_rate')
    def conversion_rate_display(self, obj):
        """Display conversion rate"""
        return format_html('<strong>{:.2f}%</strong>', obj.conversion_rate)
