"""
Serializers for testimonials app
"""

from rest_framework import serializers
from .models import Testimonial, TestimonialResponse


class TestimonialResponseSerializer(serializers.ModelSerializer):
    """Serializer for testimonial responses"""

    author_email = serializers.EmailField(source='author.email', read_only=True, allow_null=True)

    class Meta:
        model = TestimonialResponse
        fields = [
            'id', 'testimonial', 'content',
            'author', 'author_email', 'author_name', 'author_title',
            'display_on_website',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class TestimonialSerializer(serializers.ModelSerializer):
    """Serializer for testimonials"""

    customer_name = serializers.SerializerMethodField()
    customer_email = serializers.EmailField(source='customer.email', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True, allow_null=True)
    transaction_number = serializers.CharField(source='transaction.transaction_number', read_only=True, allow_null=True)
    display_name = serializers.ReadOnlyField()
    rating_stars_display = serializers.ReadOnlyField()
    is_published = serializers.ReadOnlyField()
    response = TestimonialResponseSerializer(read_only=True)

    class Meta:
        model = Testimonial
        fields = [
            'id', 'testimonial_number', 'customer', 'customer_name', 'customer_email',
            'user', 'product', 'product_name', 'transaction', 'transaction_number',
            'testimonial_type', 'title', 'content', 'excerpt',
            'video_url', 'audio_url', 'photo_url', 'thumbnail_url',
            'rating', 'service_quality_rating', 'value_for_money_rating', 'would_recommend',
            'is_featured', 'display_on_website', 'display_order',
            'display_customer_name', 'display_customer_photo', 'display_customer_location',
            'custom_display_name', 'status',
            'submitted_at', 'reviewed_at', 'reviewed_by', 'published_at', 'published_by',
            'rejection_reason', 'rejection_notes',
            'is_verified', 'verified_at', 'verified_by',
            'views_count', 'likes_count', 'shares_count',
            'meta_title', 'meta_description', 'tags', 'source', 'solicited',
            'customer_name_snapshot', 'customer_email_snapshot',
            'customer_location_snapshot', 'customer_title_snapshot', 'customer_company_snapshot',
            'consent_given', 'consent_date', 'consent_ip',
            'internal_notes', 'metadata',
            'created_at', 'updated_at', 'created_by', 'updated_by',
            'display_name', 'rating_stars_display', 'is_published', 'response'
        ]
        read_only_fields = [
            'id', 'testimonial_number', 'created_at', 'updated_at',
            'excerpt', 'customer_name_snapshot', 'customer_email_snapshot',
            'customer_location_snapshot'
        ]

    def get_customer_name(self, obj):
        """Get customer full name"""
        if obj.customer:
            return obj.customer.get_full_name()
        return None


class TestimonialListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing testimonials"""

    customer_name = serializers.SerializerMethodField()
    display_name = serializers.ReadOnlyField()

    class Meta:
        model = Testimonial
        fields = [
            'id', 'testimonial_number', 'customer', 'customer_name',
            'title', 'rating', 'status',
            'is_featured', 'display_on_website',
            'views_count', 'likes_count',
            'created_at', 'published_at',
            'display_name'
        ]
        read_only_fields = fields

    def get_customer_name(self, obj):
        """Get customer full name"""
        if obj.customer:
            return obj.customer.get_full_name()
        return None


class TestimonialPublicSerializer(serializers.ModelSerializer):
    """Public-facing serializer for testimonials (only published data)"""

    display_name = serializers.ReadOnlyField()
    rating_stars_display = serializers.ReadOnlyField()
    response = TestimonialResponseSerializer(read_only=True)

    class Meta:
        model = Testimonial
        fields = [
            'id', 'testimonial_number', 'testimonial_type',
            'title', 'content', 'excerpt',
            'video_url', 'audio_url', 'photo_url', 'thumbnail_url',
            'rating', 'would_recommend',
            'customer_location_snapshot', 'customer_title_snapshot', 'customer_company_snapshot',
            'published_at', 'tags',
            'display_name', 'rating_stars_display', 'response'
        ]
        read_only_fields = fields
