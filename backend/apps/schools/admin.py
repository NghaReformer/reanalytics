"""
Admin configuration for Schools app
"""

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from .models import School, SchoolFaculty, Specialization


class SchoolFacultyInline(admin.TabularInline):
    """Inline admin for school faculties"""
    model = SchoolFaculty
    extra = 0
    fields = ('faculty_name', 'faculty_code', 'is_active')


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    """Admin for School model"""

    inlines = [SchoolFacultyInline]

    list_display = (
        'school_name',
        'school_code',
        'school_type',
        'country_display',
        'city',
        'is_active',
        'created_at',
    )

    list_filter = (
        'school_type',
        'is_active',
        'country',
        'region',
        'created_at',
    )

    search_fields = (
        'school_name',
        'school_code',
        'city',
        'email',
        'phone',
    )

    autocomplete_fields = ('country', 'region')

    ordering = ('school_name',)

    list_per_page = 50

    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        (_('School Information'), {
            'fields': (
                'school_name',
                'school_code',
                'school_type',
            )
        }),
        (_('Location'), {
            'fields': (
                'country',
                'region',
                'city',
                'address',
                'latitude',
                'longitude',
            )
        }),
        (_('Contact'), {
            'fields': (
                'phone',
                'email',
                'website',
            )
        }),
        (_('Status & Metadata'), {
            'fields': (
                'is_active',
                'metadata',
                'created_at',
                'updated_at',
            )
        }),
    )

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related('country', 'region')

    @admin.display(description='Country', ordering='country')
    def country_display(self, obj):
        """Display country"""
        return obj.country.country_name if obj.country else '-'


@admin.register(SchoolFaculty)
class SchoolFacultyAdmin(admin.ModelAdmin):
    """Admin for SchoolFaculty model"""

    list_display = (
        'faculty_name',
        'faculty_code',
        'school_display',
        'is_active',
        'created_at',
    )

    list_filter = (
        'is_active',
        'school',
        'created_at',
    )

    search_fields = (
        'faculty_name',
        'faculty_code',
        'school__school_name',
        'description',
    )

    autocomplete_fields = ('school',)

    ordering = ('faculty_name',)

    list_per_page = 50

    readonly_fields = ('created_at',)

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related('school')

    @admin.display(description='School', ordering='school')
    def school_display(self, obj):
        """Display school"""
        return obj.school.school_name


@admin.register(Specialization)
class SpecializationAdmin(admin.ModelAdmin):
    """Admin for Specialization model"""

    list_display = (
        'specialization_name',
        'specialization_code',
        'faculty_display',
        'school_display',
        'is_active',
        'created_at',
    )

    list_filter = (
        'is_active',
        'faculty__school',
        'created_at',
    )

    search_fields = (
        'specialization_name',
        'specialization_code',
        'faculty__faculty_name',
        'faculty__school__school_name',
        'description',
    )

    autocomplete_fields = ('faculty',)

    ordering = ('specialization_name',)

    list_per_page = 50

    readonly_fields = ('created_at',)

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related('faculty__school')

    @admin.display(description='Faculty', ordering='faculty')
    def faculty_display(self, obj):
        """Display faculty"""
        return obj.faculty.faculty_name

    @admin.display(description='School')
    def school_display(self, obj):
        """Display school"""
        return obj.faculty.school.school_name
