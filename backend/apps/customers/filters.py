"""
Filters for Customer models
Provides comprehensive filtering including mandatory timestamp filtering
"""

import django_filters
from django.db.models import Q
from .models import Customer, CustomerLocation, CustomerSatisfaction


class CustomerFilter(django_filters.FilterSet):
    """
    Comprehensive filter for Customer model
    Supports incremental sync via timestamp filtering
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

    # Last purchase at filters
    last_purchase_at = django_filters.DateTimeFilter()
    last_purchase_at__gte = django_filters.DateTimeFilter(field_name='last_purchase_at', lookup_expr='gte')
    last_purchase_at__lte = django_filters.DateTimeFilter(field_name='last_purchase_at', lookup_expr='lte')
    last_purchase_at__isnull = django_filters.BooleanFilter(field_name='last_purchase_at', lookup_expr='isnull')

    # Agent application date filters
    agent_application_date = django_filters.DateTimeFilter()
    agent_application_date__gte = django_filters.DateTimeFilter(field_name='agent_application_date', lookup_expr='gte')
    agent_application_date__lte = django_filters.DateTimeFilter(field_name='agent_application_date', lookup_expr='lte')
    agent_application_date__isnull = django_filters.BooleanFilter(field_name='agent_application_date', lookup_expr='isnull')

    # ===== FOREIGN KEY FILTERS =====
    user = django_filters.UUIDFilter()
    user__isnull = django_filters.BooleanFilter(field_name='user', lookup_expr='isnull')
    country = django_filters.UUIDFilter()
    region_1 = django_filters.UUIDFilter()
    region_2 = django_filters.UUIDFilter()
    school = django_filters.UUIDFilter()
    school__isnull = django_filters.BooleanFilter(field_name='school', lookup_expr='isnull')
    faculty = django_filters.UUIDFilter()
    specialization = django_filters.UUIDFilter()
    referred_by_agent = django_filters.UUIDFilter()
    referred_by_agent__isnull = django_filters.BooleanFilter(field_name='referred_by_agent', lookup_expr='isnull')
    parent_agent = django_filters.UUIDFilter()
    converted_to_agent = django_filters.UUIDFilter()
    converted_to_agent__isnull = django_filters.BooleanFilter(field_name='converted_to_agent', lookup_expr='isnull')

    # ===== CHOICE FIELD FILTERS =====
    customer_type = django_filters.ChoiceFilter(choices=Customer.CUSTOMER_TYPE_CHOICES)
    payment_status = django_filters.ChoiceFilter(choices=Customer.PAYMENT_STATUS_CHOICES)
    agent_application_status = django_filters.CharFilter(lookup_expr='iexact')

    # ===== BOOLEAN FIELD FILTERS =====
    is_active = django_filters.BooleanFilter()
    wants_to_become_agent = django_filters.BooleanFilter()

    # ===== TEXT FIELD FILTERS =====
    customer_number = django_filters.CharFilter(lookup_expr='iexact')
    customer_number__contains = django_filters.CharFilter(field_name='customer_number', lookup_expr='icontains')
    email = django_filters.CharFilter(lookup_expr='icontains')
    first_name = django_filters.CharFilter(lookup_expr='icontains')
    last_name = django_filters.CharFilter(lookup_expr='icontains')
    phone = django_filters.CharFilter(lookup_expr='icontains')
    city = django_filters.CharFilter(lookup_expr='icontains')
    customer_segment = django_filters.CharFilter(lookup_expr='icontains')
    registration_source = django_filters.CharFilter(lookup_expr='icontains')
    student_id = django_filters.CharFilter(lookup_expr='icontains')
    imel_code = django_filters.CharFilter(lookup_expr='iexact')

    # ===== NUMERIC FIELD FILTERS =====
    total_lifetime_value = django_filters.NumberFilter()
    total_lifetime_value__gte = django_filters.NumberFilter(field_name='total_lifetime_value', lookup_expr='gte')
    total_lifetime_value__lte = django_filters.NumberFilter(field_name='total_lifetime_value', lookup_expr='lte')
    total_lifetime_value__gt = django_filters.NumberFilter(field_name='total_lifetime_value', lookup_expr='gt')
    total_lifetime_value__lt = django_filters.NumberFilter(field_name='total_lifetime_value', lookup_expr='lt')

    outstanding_balance = django_filters.NumberFilter()
    outstanding_balance__gte = django_filters.NumberFilter(field_name='outstanding_balance', lookup_expr='gte')
    outstanding_balance__lte = django_filters.NumberFilter(field_name='outstanding_balance', lookup_expr='lte')
    outstanding_balance__gt = django_filters.NumberFilter(field_name='outstanding_balance', lookup_expr='gt')

    credit_limit = django_filters.NumberFilter()
    credit_limit__gte = django_filters.NumberFilter(field_name='credit_limit', lookup_expr='gte')
    credit_limit__lte = django_filters.NumberFilter(field_name='credit_limit', lookup_expr='lte')

    referral_level = django_filters.NumberFilter()
    enrollment_year = django_filters.NumberFilter()
    graduation_year = django_filters.NumberFilter()
    graduation_year__gte = django_filters.NumberFilter(field_name='graduation_year', lookup_expr='gte')
    graduation_year__lte = django_filters.NumberFilter(field_name='graduation_year', lookup_expr='lte')

    # ===== DATE FIELD FILTERS =====
    date_of_birth = django_filters.DateFilter()
    date_of_birth__gte = django_filters.DateFilter(field_name='date_of_birth', lookup_expr='gte')
    date_of_birth__lte = django_filters.DateFilter(field_name='date_of_birth', lookup_expr='lte')
    date_of_birth__year = django_filters.NumberFilter(field_name='date_of_birth', lookup_expr='year')

    class Meta:
        model = Customer
        fields = [
            'customer_type', 'payment_status', 'is_active', 'country', 'school',
            'referred_by_agent', 'agent_application_status', 'wants_to_become_agent',
            'customer_segment', 'registration_source', 'gender'
        ]


class CustomerLocationFilter(django_filters.FilterSet):
    """Filter for CustomerLocation model"""

    # ===== MANDATORY TIMESTAMP FILTERING =====
    created_at = django_filters.DateTimeFilter()
    created_at__gte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_at__lte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    created_at__range = django_filters.DateTimeFromToRangeFilter(field_name='created_at')

    updated_at = django_filters.DateTimeFilter()
    updated_at__gte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='gte')
    updated_at__lte = django_filters.DateTimeFilter(field_name='updated_at', lookup_expr='lte')
    updated_at__range = django_filters.DateTimeFromToRangeFilter(field_name='updated_at')

    detected_at = django_filters.DateTimeFilter()
    detected_at__gte = django_filters.DateTimeFilter(field_name='detected_at', lookup_expr='gte')
    detected_at__lte = django_filters.DateTimeFilter(field_name='detected_at', lookup_expr='lte')

    # ===== FOREIGN KEY FILTERS =====
    customer = django_filters.UUIDFilter()

    # ===== CHOICE FIELD FILTERS =====
    location_type = django_filters.ChoiceFilter(choices=CustomerLocation.LOCATION_TYPE_CHOICES)

    # ===== BOOLEAN FIELD FILTERS =====
    is_primary = django_filters.BooleanFilter()

    # ===== TEXT FIELD FILTERS =====
    country_code = django_filters.CharFilter(lookup_expr='iexact')
    country_name = django_filters.CharFilter(lookup_expr='icontains')
    state_province = django_filters.CharFilter(lookup_expr='icontains')
    city = django_filters.CharFilter(lookup_expr='icontains')
    postal_code = django_filters.CharFilter(lookup_expr='icontains')
    timezone = django_filters.CharFilter(lookup_expr='iexact')

    class Meta:
        model = CustomerLocation
        fields = ['customer', 'location_type', 'country_code', 'is_primary']


class CustomerSatisfactionFilter(django_filters.FilterSet):
    """Filter for CustomerSatisfaction model"""

    # ===== MANDATORY TIMESTAMP FILTERING =====
    created_at = django_filters.DateTimeFilter()
    created_at__gte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_at__lte = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    created_at__range = django_filters.DateTimeFromToRangeFilter(field_name='created_at')

    responded_at = django_filters.DateTimeFilter()
    responded_at__gte = django_filters.DateTimeFilter(field_name='responded_at', lookup_expr='gte')
    responded_at__lte = django_filters.DateTimeFilter(field_name='responded_at', lookup_expr='lte')
    responded_at__isnull = django_filters.BooleanFilter(field_name='responded_at', lookup_expr='isnull')

    # ===== FOREIGN KEY FILTERS =====
    customer = django_filters.UUIDFilter()
    transaction = django_filters.UUIDFilter()
    transaction__isnull = django_filters.BooleanFilter(field_name='transaction', lookup_expr='isnull')
    responded_by = django_filters.UUIDFilter()
    responded_by__isnull = django_filters.BooleanFilter(field_name='responded_by', lookup_expr='isnull')

    # ===== CHOICE FIELD FILTERS =====
    status = django_filters.ChoiceFilter(choices=CustomerSatisfaction.STATUS_CHOICES)

    # ===== NUMERIC FIELD FILTERS =====
    satisfaction_level = django_filters.NumberFilter()
    satisfaction_level__gte = django_filters.NumberFilter(field_name='satisfaction_level', lookup_expr='gte')
    satisfaction_level__lte = django_filters.NumberFilter(field_name='satisfaction_level', lookup_expr='lte')

    service_quality = django_filters.NumberFilter()
    service_quality__gte = django_filters.NumberFilter(field_name='service_quality', lookup_expr='gte')
    service_quality__lte = django_filters.NumberFilter(field_name='service_quality', lookup_expr='lte')

    value_for_money = django_filters.NumberFilter()
    value_for_money__gte = django_filters.NumberFilter(field_name='value_for_money', lookup_expr='gte')
    value_for_money__lte = django_filters.NumberFilter(field_name='value_for_money', lookup_expr='lte')

    # ===== BOOLEAN FIELD FILTERS =====
    would_recommend = django_filters.BooleanFilter()

    # ===== TEXT FIELD FILTERS =====
    feedback_category = django_filters.CharFilter(lookup_expr='icontains')

    class Meta:
        model = CustomerSatisfaction
        fields = [
            'customer', 'transaction', 'status', 'satisfaction_level',
            'would_recommend', 'feedback_category'
        ]
