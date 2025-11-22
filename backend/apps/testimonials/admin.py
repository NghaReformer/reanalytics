"""
Admin configuration for Testimonials app
"""

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.urls import reverse
from .models import Testimonial, TestimonialResponse


@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    """Admin for Testimonial model"""

    list_display = (
        'testimonial_number',
        'customer_display',
        'rating_display',
        'status_badge',
        'is_featured',
        'display_on_website',
        'verified_badge',
        'created_at',
    )

    list_filter = (
        'status',
        'rating',
        'is_featured',
        'display_on_website',
        'is_verified',
        'testimonial_type',
        'would_recommend',
        'created_at',
        'published_at',
    )

    search_fields = (
        'testimonial_number',
        'customer__customer_number',
        'customer__email',
        'customer__first_name',
        'customer__last_name',
        'title',
        'content',
    )

    autocomplete_fields = (
        'customer',
        'user',
        'product',
        'transaction',
        'reviewed_by',
        'published_by',
        'verified_by',
        'created_by',
        'updated_by',
    )

    ordering = ('-created_at',)

    list_per_page = 50

    date_hierarchy = 'created_at'

    readonly_fields = (
        'id',
        'views_count',
        'likes_count',
        'shares_count',
        'submitted_at',
        'reviewed_at',
        'published_at',
        'verified_at',
        'created_at',
        'updated_at',
        'customer_name_snapshot',
        'customer_email_snapshot',
        'customer_location_snapshot',
    )

    fieldsets = (
        (_('Testimonial Information'), {
            'fields': (
                'testimonial_number',
                'customer',
                'user',
                'product',
                'transaction',
            )
        }),
        (_('Content'), {
            'fields': (
                'testimonial_type',
                'title',
                'content',
                'excerpt',
            )
        }),
        (_('Media'), {
            'fields': (
                'video_url',
                'audio_url',
                'photo_url',
                'thumbnail_url',
            ),
            'classes': ('collapse',)
        }),
        (_('Ratings'), {
            'fields': (
                'rating',
                'service_quality_rating',
                'value_for_money_rating',
                'would_recommend',
            )
        }),
        (_('Display Settings'), {
            'fields': (
                'is_featured',
                'display_on_website',
                'display_order',
                'display_customer_name',
                'display_customer_photo',
                'display_customer_location',
                'custom_display_name',
            )
        }),
        (_('Status & Workflow'), {
            'fields': (
                'status',
                'submitted_at',
                'reviewed_at',
                'reviewed_by',
                'published_at',
                'published_by',
                'rejection_reason',
                'rejection_notes',
            )
        }),
        (_('Verification'), {
            'fields': (
                'is_verified',
                'verified_at',
                'verified_by',
            ),
            'classes': ('collapse',)
        }),
        (_('Engagement'), {
            'fields': (
                'views_count',
                'likes_count',
                'shares_count',
            ),
            'classes': ('collapse',)
        }),
        (_('SEO'), {
            'fields': (
                'meta_title',
                'meta_description',
            ),
            'classes': ('collapse',)
        }),
        (_('Categorization'), {
            'fields': (
                'tags',
                'source',
                'solicited',
            ),
            'classes': ('collapse',)
        }),
        (_('Customer Snapshot'), {
            'fields': (
                'customer_name_snapshot',
                'customer_email_snapshot',
                'customer_location_snapshot',
                'customer_title_snapshot',
                'customer_company_snapshot',
            ),
            'classes': ('collapse',)
        }),
        (_('Consent'), {
            'fields': (
                'consent_given',
                'consent_date',
                'consent_ip',
            ),
            'classes': ('collapse',)
        }),
        (_('Internal'), {
            'fields': (
                'internal_notes',
                'metadata',
                'created_at',
                'updated_at',
                'created_by',
                'updated_by',
            ),
            'classes': ('collapse',)
        }),
    )

    actions = [
        'approve_testimonials',
        'reject_testimonials',
        'publish_testimonials',
        'feature_testimonials',
        'unfeature_testimonials',
    ]

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related(
            'customer',
            'user',
            'product',
            'transaction',
            'reviewed_by',
            'published_by',
            'verified_by',
            'created_by',
            'updated_by',
        )

    @admin.display(description='Customer', ordering='customer')
    def customer_display(self, obj):
        """Display customer"""
        url = reverse('admin:customers_customer_change', args=[obj.customer.pk])
        return format_html('<a href="{}">{}</a>', url, obj.customer.get_full_name())

    @admin.display(description='Rating', ordering='rating')
    def rating_display(self, obj):
        """Display rating as stars"""
        stars = '&#9733;' * obj.rating + '&#9734;' * (5 - obj.rating)
        return format_html('<span style="color: gold; font-size: 16px;">{}</span>', stars)

    @admin.display(description='Status')
    def status_badge(self, obj):
        """Display status with color coding"""
        colors = {
            'pending': 'orange',
            'approved': 'blue',
            'rejected': 'red',
            'published': 'green',
            'archived': 'gray',
        }
        color = colors.get(obj.status, 'black')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display()
        )

    @admin.display(description='Verified', boolean=True)
    def verified_badge(self, obj):
        """Display verified status"""
        return obj.is_verified

    @admin.action(description='Approve selected testimonials')
    def approve_testimonials(self, request, queryset):
        """Approve testimonials"""
        updated = 0
        for testimonial in queryset.filter(status='pending'):
            testimonial.approve(request.user)
            updated += 1
        self.message_user(request, f'{updated} testimonial(s) approved.')

    @admin.action(description='Reject selected testimonials')
    def reject_testimonials(self, request, queryset):
        """Reject testimonials"""
        updated = 0
        for testimonial in queryset.filter(status='pending'):
            testimonial.reject(request.user)
            updated += 1
        self.message_user(request, f'{updated} testimonial(s) rejected.')

    @admin.action(description='Publish selected testimonials')
    def publish_testimonials(self, request, queryset):
        """Publish testimonials"""
        updated = 0
        for testimonial in queryset.filter(status__in=['pending', 'approved']):
            testimonial.publish(request.user)
            updated += 1
        self.message_user(request, f'{updated} testimonial(s) published.')

    @admin.action(description='Feature testimonials')
    def feature_testimonials(self, request, queryset):
        """Feature testimonials"""
        updated = queryset.filter(status='published').update(is_featured=True)
        self.message_user(request, f'{updated} testimonial(s) featured.')

    @admin.action(description='Unfeature testimonials')
    def unfeature_testimonials(self, request, queryset):
        """Unfeature testimonials"""
        updated = queryset.update(is_featured=False)
        self.message_user(request, f'{updated} testimonial(s) unfeatured.')


@admin.register(TestimonialResponse)
class TestimonialResponseAdmin(admin.ModelAdmin):
    """Admin for TestimonialResponse model"""

    list_display = (
        'testimonial_display',
        'author_display',
        'display_on_website',
        'created_at',
    )

    list_filter = (
        'display_on_website',
        'created_at',
    )

    search_fields = (
        'testimonial__testimonial_number',
        'content',
        'author_name',
    )

    autocomplete_fields = (
        'testimonial',
        'author',
    )

    ordering = ('-created_at',)

    list_per_page = 50

    readonly_fields = ('created_at', 'updated_at')

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related('testimonial', 'author')

    @admin.display(description='Testimonial', ordering='testimonial')
    def testimonial_display(self, obj):
        """Display testimonial"""
        url = reverse('admin:testimonials_testimonial_change', args=[obj.testimonial.pk])
        return format_html('<a href="{}">{}</a>', url, obj.testimonial.testimonial_number)

    @admin.display(description='Author')
    def author_display(self, obj):
        """Display author"""
        return obj.author_name or (obj.author.get_full_name() if obj.author else '-')
