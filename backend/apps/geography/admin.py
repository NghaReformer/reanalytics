"""
Admin configuration for Geography app
"""

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Country, Region


@admin.register(Country)
class CountryAdmin(admin.ModelAdmin):
    """Admin for Country model"""

    list_display = (
        'country_name',
        'country_code',
        'region',
        'is_active',
        'created_at',
    )

    list_filter = (
        'is_active',
        'region',
        'created_at',
    )

    search_fields = (
        'country_name',
        'country_code',
    )

    ordering = ('country_name',)

    list_per_page = 100

    readonly_fields = ('created_at',)

    fieldsets = (
        (_('Country Information'), {
            'fields': (
                'country_code',
                'country_name',
                'region',
            )
        }),
        (_('Status'), {
            'fields': (
                'is_active',
                'created_at',
            )
        }),
    )


@admin.register(Region)
class RegionAdmin(admin.ModelAdmin):
    """Admin for Region model"""

    list_display = (
        'region_name',
        'region_code',
        'country',
        'region_level',
        'parent_region',
        'is_active',
        'created_at',
    )

    list_filter = (
        'is_active',
        'region_level',
        'country',
        'created_at',
    )

    search_fields = (
        'region_name',
        'region_code',
        'country__country_name',
    )

    autocomplete_fields = (
        'country',
        'parent_region',
    )

    ordering = ('region_name',)

    list_per_page = 100

    readonly_fields = ('created_at',)

    fieldsets = (
        (_('Region Information'), {
            'fields': (
                'country',
                'region_level',
                'region_code',
                'region_name',
                'parent_region',
            )
        }),
        (_('Geographic Coordinates'), {
            'fields': (
                'latitude',
                'longitude',
            ),
            'classes': ('collapse',)
        }),
        (_('Status'), {
            'fields': (
                'is_active',
                'created_at',
            )
        }),
    )

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related('country', 'parent_region')
