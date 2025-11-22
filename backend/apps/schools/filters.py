"""
Filters for School models
Provides comprehensive filtering including mandatory timestamp filtering
"""

import django_filters
from django.db.models import Q
from .models import School, SchoolFaculty, Specialization


class SchoolFilter(django_filters.FilterSet):
    """
    Comprehensive filter for School model
    Supports location-based filtering and incremental sync
    """

    # ===== MANDATORY TIMESTAMP FILTERING =====
    created_at = django_filters.DateTimeFilter()
    created_at__gte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_at__lte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    created_at__range = django_filters.DateTimeFromToRangeFilter(field_name='created_at')

    updated_at = django_filters.DateTimeFilter()
    updated_at__gte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='gte')
    updated_at__lte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='lte')
    updated_at__range = django_filters.DateTimeFromToRangeFilter(field_name='updated_at')

    # ===== FOREIGN KEY FILTERS =====
    country = django_filters.NumberFilter()
    region = django_filters.NumberFilter()

    # ===== CHOICE FIELD FILTERS =====
    school_type = django_filters.ChoiceFilter(choices=School.SCHOOL_TYPE_CHOICES)

    # ===== BOOLEAN FIELD FILTERS =====
    is_active = django_filters.BooleanFilter()

    # ===== TEXT FIELD FILTERS =====
    school_name = django_filters.CharFilter(lookup_expr='icontains')
    school_code = django_filters.CharFilter(lookup_expr='iexact')
    city = django_filters.CharFilter(lookup_expr='icontains')
    email = django_filters.CharFilter(lookup_expr='icontains')
    phone = django_filters.CharFilter(lookup_expr='icontains')

    class Meta:
        model = School
        fields = ['country', 'region', 'school_type', 'is_active']


class SchoolFacultyFilter(django_filters.FilterSet):
    """Filter for SchoolFaculty model"""

    # ===== MANDATORY TIMESTAMP FILTERING =====
    created_at = django_filters.DateTimeFilter()
    created_at__gte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_at__lte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    created_at__range = django_filters.DateTimeFromToRangeFilter(field_name='created_at')

    updated_at = django_filters.DateTimeFilter()
    updated_at__gte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='gte')
    updated_at__lte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='lte')
    updated_at__range = django_filters.DateTimeFromToRangeFilter(field_name='updated_at')

    # ===== FOREIGN KEY FILTERS =====
    school = django_filters.NumberFilter()

    # ===== BOOLEAN FIELD FILTERS =====
    is_active = django_filters.BooleanFilter()

    # ===== TEXT FIELD FILTERS =====
    faculty_name = django_filters.CharFilter(lookup_expr='icontains')
    faculty_code = django_filters.CharFilter(lookup_expr='iexact')

    class Meta:
        model = SchoolFaculty
        fields = ['school', 'is_active']


class SpecializationFilter(django_filters.FilterSet):
    """Filter for Specialization model"""

    # ===== MANDATORY TIMESTAMP FILTERING =====
    created_at = django_filters.DateTimeFilter()
    created_at__gte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_at__lte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    created_at__range = django_filters.DateTimeFromToRangeFilter(field_name='created_at')

    updated_at = django_filters.DateTimeFilter()
    updated_at__gte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='gte')
    updated_at__lte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='lte')
    updated_at__range = django_filters.DateTimeFromToRangeFilter(field_name='updated_at')

    # ===== FOREIGN KEY FILTERS =====
    school = django_filters.NumberFilter()
    faculty = django_filters.NumberFilter()

    # ===== BOOLEAN FIELD FILTERS =====
    is_active = django_filters.BooleanFilter()

    # ===== TEXT FIELD FILTERS =====
    specialization_name = django_filters.CharFilter(lookup_expr='icontains')
    specialization_code = django_filters.CharFilter(lookup_expr='iexact')

    class Meta:
        model = Specialization
        fields = ['school', 'faculty', 'is_active']
