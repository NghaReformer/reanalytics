"""
Admin configuration for Core app
"""

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from .models import SystemBranding, SystemConfig, IdempotencyKey


@admin.register(SystemBranding)
class SystemBrandingAdmin(admin.ModelAdmin):
    """Admin for SystemBranding model (Singleton)"""

    list_display = (
        'company_name',
        'version',
        'is_active',
        'updated_at',
        'updated_by',
    )

    readonly_fields = (
        'version',
        'created_at',
        'updated_at',
    )

    fieldsets = (
        (_('Company Information'), {
            'fields': (
                'company_name',
                'company_legal_name',
                'tagline',
                'description',
            )
        }),
        (_('Brand Colors'), {
            'fields': (
                'primary_color',
                'secondary_color',
                'accent_color_1',
                'accent_color_2',
                'text_color',
                'background_color',
            )
        }),
        (_('Logos and Images'), {
            'fields': (
                'logo_url',
                'logo_dark_url',
                'logo_icon_url',
                'logo_text_url',
                'favicon_url',
                'hero_image_url',
                'og_image_url',
            )
        }),
        (_('Typography'), {
            'fields': (
                'primary_font',
                'secondary_font',
                'heading_font',
            ),
            'classes': ('collapse',)
        }),
        (_('Contact Information'), {
            'fields': (
                'contact_email',
                'support_email',
                'sales_email',
                'phone',
                'address',
            ),
            'classes': ('collapse',)
        }),
        (_('Social Media'), {
            'fields': (
                'website_url',
                'facebook_url',
                'twitter_url',
                'linkedin_url',
                'instagram_url',
                'youtube_url',
                'github_url',
            ),
            'classes': ('collapse',)
        }),
        (_('Legal'), {
            'fields': (
                'terms_url',
                'privacy_url',
                'copyright_text',
            ),
            'classes': ('collapse',)
        }),
        (_('Custom Code'), {
            'fields': (
                'custom_css',
                'custom_js',
            ),
            'classes': ('collapse',)
        }),
        (_('Metadata'), {
            'fields': (
                'version',
                'is_active',
                'metadata',
                'created_at',
                'updated_at',
                'updated_by',
            )
        }),
    )

    def has_add_permission(self, request):
        """Only allow one instance (singleton)"""
        return not SystemBranding.objects.exists()

    def has_delete_permission(self, request, obj=None):
        """Prevent deletion"""
        return False


@admin.register(SystemConfig)
class SystemConfigAdmin(admin.ModelAdmin):
    """Admin for SystemConfig model (Singleton)"""

    list_display = (
        'version',
        'is_active',
        'maintenance_mode',
        'updated_at',
        'updated_by',
    )

    readonly_fields = (
        'version',
        'change_log',
        'created_at',
        'updated_at',
    )

    fieldsets = (
        (_('Commission Settings'), {
            'fields': (
                'default_commission_level_1_rate',
                'default_commission_level_2_rate',
                'default_commission_level_3_rate',
                'default_commission_level_4_rate',
                'default_commission_level_5_rate',
                'max_commission_levels',
            )
        }),
        (_('Payment Settings'), {
            'fields': (
                'minimum_payout_amount',
                'payout_currency',
                'payout_frequency',
                'payout_day_of_week',
                'payout_day_of_month',
            )
        }),
        (_('Payment Methods'), {
            'fields': (
                'enable_paypal',
                'enable_stripe',
                'enable_bank_transfer',
                'enable_check',
            ),
            'classes': ('collapse',)
        }),
        (_('Referral Settings'), {
            'fields': (
                'referral_link_expiry_days',
                'referral_cookie_duration_days',
            ),
            'classes': ('collapse',)
        }),
        (_('Agent Settings'), {
            'fields': (
                'require_agent_verification',
                'auto_approve_agents',
                'agent_minimum_age',
            ),
            'classes': ('collapse',)
        }),
        (_('Customer Settings'), {
            'fields': (
                'allow_guest_checkout',
                'require_email_verification',
            ),
            'classes': ('collapse',)
        }),
        (_('Subscription Settings'), {
            'fields': (
                'trial_period_days',
                'enable_auto_renewal',
                'dunning_max_retries',
            ),
            'classes': ('collapse',)
        }),
        (_('Email Settings'), {
            'fields': (
                'from_email',
                'from_name',
                'reply_to_email',
                'enable_email_notifications',
                'email_templates',
            ),
            'classes': ('collapse',)
        }),
        (_('Feature Flags'), {
            'fields': (
                'enable_referral_system',
                'enable_testimonials',
                'enable_subscriptions',
                'enable_quickbooks_sync',
                'enable_reporting',
                'enable_multi_currency',
                'enable_tax_calculation',
                'enable_api',
            ),
            'classes': ('collapse',)
        }),
        (_('Security Settings'), {
            'fields': (
                'session_timeout_minutes',
                'password_min_length',
                'require_strong_password',
                'enable_two_factor_auth',
                'max_login_attempts',
                'lockout_duration_minutes',
            ),
            'classes': ('collapse',)
        }),
        (_('API Settings'), {
            'fields': (
                'api_rate_limit_per_minute',
            ),
            'classes': ('collapse',)
        }),
        (_('Localization'), {
            'fields': (
                'default_timezone',
                'default_language',
                'default_currency',
                'date_format',
                'time_format',
            ),
            'classes': ('collapse',)
        }),
        (_('Reporting'), {
            'fields': (
                'fiscal_year_start_month',
                'fiscal_year_start_day',
            ),
            'classes': ('collapse',)
        }),
        (_('Maintenance'), {
            'fields': (
                'maintenance_mode',
                'maintenance_message',
            )
        }),
        (_('Custom Settings'), {
            'fields': (
                'custom_settings',
            ),
            'classes': ('collapse',)
        }),
        (_('Metadata'), {
            'fields': (
                'version',
                'is_active',
                'change_log',
                'created_at',
                'updated_at',
                'updated_by',
            )
        }),
    )

    def has_add_permission(self, request):
        """Only allow one instance (singleton)"""
        return not SystemConfig.objects.exists()

    def has_delete_permission(self, request, obj=None):
        """Prevent deletion"""
        return False


@admin.register(IdempotencyKey)
class IdempotencyKeyAdmin(admin.ModelAdmin):
    """Admin for IdempotencyKey model"""

    list_display = (
        'key_display',
        'request_method',
        'request_path_display',
        'response_status',
        'user_display',
        'created_at',
        'expires_at',
        'is_expired_display',
    )

    list_filter = (
        'request_method',
        'response_status',
        'created_at',
        'expires_at',
    )

    search_fields = (
        'key',
        'request_path',
        'user__email',
        'ip_address',
    )

    readonly_fields = (
        'id',
        'key',
        'request_path',
        'request_method',
        'request_body_hash',
        'response_status',
        'response_body',
        'response_headers',
        'user',
        'ip_address',
        'user_agent',
        'created_at',
        'expires_at',
        'is_expired_display',
        'formatted_response_body',
        'formatted_response_headers',
    )

    fieldsets = (
        (_('Request Details'), {
            'fields': (
                'key',
                'request_path',
                'request_method',
                'request_body_hash',
            )
        }),
        (_('Response Details'), {
            'fields': (
                'response_status',
                'formatted_response_body',
                'formatted_response_headers',
            )
        }),
        (_('Metadata'), {
            'fields': (
                'user',
                'ip_address',
                'user_agent',
                'created_at',
                'expires_at',
                'is_expired_display',
            )
        }),
    )

    def has_add_permission(self, request):
        """Prevent manual creation (created by middleware)"""
        return False

    def has_change_permission(self, request, obj=None):
        """Prevent editing (immutable records)"""
        return False

    def key_display(self, obj):
        """Display truncated key"""
        if len(obj.key) > 40:
            return f"{obj.key[:40]}..."
        return obj.key
    key_display.short_description = 'Idempotency Key'

    def request_path_display(self, obj):
        """Display truncated path"""
        if len(obj.request_path) > 50:
            return f"{obj.request_path[:50]}..."
        return obj.request_path
    request_path_display.short_description = 'Request Path'

    def user_display(self, obj):
        """Display user email or 'Anonymous'"""
        return obj.user.email if obj.user else 'Anonymous'
    user_display.short_description = 'User'

    def is_expired_display(self, obj):
        """Display expiration status with color"""
        is_expired = obj.is_expired()
        if is_expired:
            return format_html(
                '<span style="color: red; font-weight: bold;">Expired</span>'
            )
        else:
            return format_html(
                '<span style="color: green; font-weight: bold;">Valid</span>'
            )
    is_expired_display.short_description = 'Status'

    def formatted_response_body(self, obj):
        """Display formatted JSON response"""
        import json
        try:
            formatted = json.dumps(obj.response_body, indent=2)
            return format_html('<pre>{}</pre>', formatted)
        except Exception:
            return obj.response_body
    formatted_response_body.short_description = 'Response Body'

    def formatted_response_headers(self, obj):
        """Display formatted JSON headers"""
        import json
        try:
            formatted = json.dumps(obj.response_headers, indent=2)
            return format_html('<pre>{}</pre>', formatted)
        except Exception:
            return obj.response_headers
    formatted_response_headers.short_description = 'Response Headers'

    actions = ['delete_selected_keys']

    def delete_selected_keys(self, request, queryset):
        """Bulk delete action for cleanup"""
        count = queryset.count()
        queryset.delete()
        self.message_user(
            request,
            f'Successfully deleted {count} idempotency key(s).'
        )
    delete_selected_keys.short_description = 'Delete selected idempotency keys'
