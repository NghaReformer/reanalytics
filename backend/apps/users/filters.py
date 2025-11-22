"""
Filters for User models
Provides comprehensive filtering including mandatory timestamp filtering
"""

import django_filters
from django.db.models import Q
from .models import User, Role


class UserFilter(django_filters.FilterSet):
    """
    Comprehensive filter for User model
    Supports user management and incremental sync
    """

    # ===== MANDATORY TIMESTAMP FILTERING =====
    # Created at filters
    created_at = django_filters.DateTimeFilter()
    created_at__gte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_at__lte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    created_at__gt = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gt')
    created_at__lt = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lt')
    created_at__range = django_filters.DateTimeFromToRangeFilter(field_name='created_at')

    # Updated at filters
    updated_at = django_filters.DateTimeFilter()
    updated_at__gte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='gte')
    updated_at__lte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='lte')
    updated_at__gt = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='gt')
    updated_at__lt = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='lt')
    updated_at__range = django_filters.DateTimeFromToRangeFilter(field_name='updated_at')

    # Last login filters
    last_login = django_filters.DateTimeFilter()
    last_login__gte = django_filters.DateTimeFilter(field_name='last_login', lookup_expr='gte')
    last_login__lte = django_filters.DateTimeFilter(field_name='last_login', lookup_expr='lte')
    last_login__isnull = django_filters.BooleanFilter(field_name='last_login', lookup_expr='isnull')

    # Email verified at filters
    email_verified_at = django_filters.DateTimeFilter()
    email_verified_at__gte = django_filters.DateTimeFilter(field_name='email_verified_at', lookup_expr='gte')
    email_verified_at__lte = django_filters.DateTimeFilter(field_name='email_verified_at', lookup_expr='lte')
    email_verified_at__isnull = django_filters.BooleanFilter(field_name='email_verified_at', lookup_expr='isnull')

    # Email verification sent at filters
    email_verification_sent_at = django_filters.DateTimeFilter()
    email_verification_sent_at__gte = django_filters.DateTimeFilter(field_name='email_verification_sent_at', lookup_expr='gte')
    email_verification_sent_at__lte = django_filters.DateTimeFilter(field_name='email_verification_sent_at', lookup_expr='lte')
    email_verification_sent_at__isnull = django_filters.BooleanFilter(field_name='email_verification_sent_at', lookup_expr='isnull')

    # Last password change filters
    last_password_change = django_filters.DateTimeFilter()
    last_password_change__gte = django_filters.DateTimeFilter(field_name='last_password_change', lookup_expr='gte')
    last_password_change__lte = django_filters.DateTimeFilter(field_name='last_password_change', lookup_expr='lte')
    last_password_change__isnull = django_filters.BooleanFilter(field_name='last_password_change', lookup_expr='isnull')

    # Account locked until filters
    account_locked_until = django_filters.DateTimeFilter()
    account_locked_until__gte = django_filters.DateTimeFilter(field_name='account_locked_until', lookup_expr='gte')
    account_locked_until__lte = django_filters.DateTimeFilter(field_name='account_locked_until', lookup_expr='lte')
    account_locked_until__isnull = django_filters.BooleanFilter(field_name='account_locked_until', lookup_expr='isnull')

    # ===== BOOLEAN FIELD FILTERS =====
    is_active = django_filters.BooleanFilter()
    is_staff = django_filters.BooleanFilter()
    is_verified = django_filters.BooleanFilter()
    is_superuser = django_filters.BooleanFilter()

    # ===== TEXT FIELD FILTERS =====
    email = django_filters.CharFilter(lookup_expr='icontains')
    first_name = django_filters.CharFilter(lookup_expr='icontains')
    last_name = django_filters.CharFilter(lookup_expr='icontains')
    phone = django_filters.CharFilter(lookup_expr='icontains')
    timezone = django_filters.CharFilter(lookup_expr='iexact')
    language = django_filters.CharFilter(lookup_expr='iexact')

    # ===== NUMERIC FIELD FILTERS =====
    failed_login_attempts = django_filters.NumberFilter()
    failed_login_attempts__gte = django_filters.NumberFilter(field_name='failed_login_attempts', lookup_expr='gte')
    failed_login_attempts__lte = django_filters.NumberFilter(field_name='failed_login_attempts', lookup_expr='lte')
    failed_login_attempts__gt = django_filters.NumberFilter(field_name='failed_login_attempts', lookup_expr='gt')

    class Meta:
        model = User
        fields = [
            'is_active', 'is_staff', 'is_verified', 'is_superuser',
            'timezone', 'language'
        ]


class RoleFilter(django_filters.FilterSet):
    """Filter for Role model"""

    # ===== MANDATORY TIMESTAMP FILTERING =====
    created_at = django_filters.DateTimeFilter()
    created_at__gte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_at__lte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    created_at__range = django_filters.DateTimeFromToRangeFilter(field_name='created_at')

    updated_at = django_filters.DateTimeFilter()
    updated_at__gte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='gte')
    updated_at__lte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='lte')
    updated_at__range = django_filters.DateTimeFromToRangeFilter(field_name='updated_at')

    # ===== BOOLEAN FIELD FILTERS =====
    is_active = django_filters.BooleanFilter()

    # ===== TEXT FIELD FILTERS =====
    name = django_filters.CharFilter(lookup_expr='icontains')
    code = django_filters.CharFilter(lookup_expr='iexact')

    class Meta:
        model = Role
        fields = ['is_active', 'code']
