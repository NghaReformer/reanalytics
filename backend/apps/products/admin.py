"""
Admin configuration for Products app
"""

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from .models import ProductCategory, Product, ProductPrice


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    """Admin for ProductCategory model"""

    list_display = (
        'name',
        'slug',
        'parent_category',
        'sort_order',
        'is_active',
        'created_at',
    )

    list_filter = (
        'is_active',
        'parent_category',
        'created_at',
    )

    search_fields = ('name', 'slug', 'description')

    prepopulated_fields = {'slug': ('name',)}

    ordering = ('sort_order', 'name')

    list_per_page = 50

    readonly_fields = ('created_at', 'updated_at')


class ProductPriceInline(admin.TabularInline):
    """Inline admin for product prices"""
    model = ProductPrice
    extra = 0
    fields = ('price_type', 'amount', 'currency', 'is_current', 'effective_from', 'effective_to')
    readonly_fields = ('effective_from',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    """Admin for Product model"""

    inlines = [ProductPriceInline]

    list_display = (
        'name',
        'category',
        'product_type',
        'status_badge',
        'created_at',
    )

    list_filter = (
        'product_type',
        'status',
        'category',
        'difficulty_level',
        'created_at',
    )

    search_fields = (
        'name',
        'slug',
        'description',
        'certification_code',
    )

    prepopulated_fields = {'slug': ('name',)}

    autocomplete_fields = ('category',)

    ordering = ('-created_at',)

    list_per_page = 50

    date_hierarchy = 'created_at'

    readonly_fields = ('id', 'created_at', 'updated_at')

    fieldsets = (
        (_('Basic Information'), {
            'fields': (
                'name',
                'slug',
                'category',
                'product_type',
                'status',
            )
        }),
        (_('Description'), {
            'fields': (
                'description',
                'long_description',
            )
        }),
        (_('Course Specific'), {
            'fields': (
                'curriculum',
                'duration_days',
                'difficulty_level',
            ),
            'classes': ('collapse',)
        }),
        (_('Certification Specific'), {
            'fields': (
                'certification_provider',
                'certification_code',
                'exam_duration_minutes',
            ),
            'classes': ('collapse',)
        }),
        (_('Media'), {
            'fields': (
                'thumbnail_url',
                'preview_video_url',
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
        (_('Metadata'), {
            'fields': (
                'metadata',
                'created_at',
                'updated_at',
            ),
            'classes': ('collapse',)
        }),
    )

    @admin.display(description='Status')
    def status_badge(self, obj):
        """Display status with color coding"""
        colors = {
            'draft': 'gray',
            'active': 'green',
            'archived': 'orange',
        }
        color = colors.get(obj.status, 'black')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display()
        )


@admin.register(ProductPrice)
class ProductPriceAdmin(admin.ModelAdmin):
    """Admin for ProductPrice model"""

    list_display = (
        'product',
        'price_type',
        'amount_display',
        'is_current',
        'effective_from',
        'effective_to',
        'version',
    )

    list_filter = (
        'is_current',
        'price_type',
        'currency',
        'effective_from',
    )

    search_fields = (
        'product__name',
    )

    autocomplete_fields = ('product',)

    ordering = ('-is_current', 'product', '-effective_from')

    list_per_page = 50

    readonly_fields = ('created_at',)

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related('product')

    @admin.display(description='Amount', ordering='amount')
    def amount_display(self, obj):
        """Display amount with currency"""
        return format_html(
            '<strong>{} {}</strong>',
            obj.currency,
            obj.amount
        )
