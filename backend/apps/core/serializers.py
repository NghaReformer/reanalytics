"""
Serializers for core app
"""

from rest_framework import serializers
from .models import SystemBranding, SystemConfig


class SystemBrandingSerializer(serializers.ModelSerializer):
    """Serializer for system branding"""

    updated_by_email = serializers.EmailField(source='updated_by.email', read_only=True)

    class Meta:
        model = SystemBranding
        fields = '__all__'
        read_only_fields = ['id', 'version', 'created_at', 'updated_at', 'updated_by']


class SystemBrandingPublicSerializer(serializers.ModelSerializer):
    """Public serializer for system branding (limited fields)"""

    class Meta:
        model = SystemBranding
        fields = [
            'company_name', 'tagline', 'description',
            'primary_color', 'secondary_color', 'accent_color_1', 'accent_color_2',
            'logo_url', 'logo_dark_url', 'logo_icon_url', 'favicon_url',
            'primary_font', 'secondary_font', 'heading_font',
            'contact_email', 'phone', 'website_url',
            'facebook_url', 'twitter_url', 'linkedin_url',
            'instagram_url', 'youtube_url',
            'terms_url', 'privacy_url', 'copyright_text'
        ]


class SystemConfigSerializer(serializers.ModelSerializer):
    """Serializer for system configuration"""

    updated_by_email = serializers.EmailField(source='updated_by.email', read_only=True)

    class Meta:
        model = SystemConfig
        fields = '__all__'
        read_only_fields = [
            'id', 'version', 'change_log',
            'created_at', 'updated_at', 'updated_by'
        ]


class SystemConfigPublicSerializer(serializers.ModelSerializer):
    """Public serializer for system configuration (limited fields)"""

    class Meta:
        model = SystemConfig
        fields = [
            'default_timezone', 'default_language', 'default_currency',
            'date_format', 'time_format', 'enable_referral_system',
            'enable_testimonials', 'enable_subscriptions',
            'trial_period_days', 'allow_guest_checkout'
        ]
