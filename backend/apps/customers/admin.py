"""
Admin configuration for Customers app
"""

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from .models import Customer, CustomerLocation, CustomerSatisfaction


class CustomerLocationInline(admin.TabularInline):
    """Inline admin for customer locations"""
    model = CustomerLocation
    extra = 0
    fields = ('location_type', 'country_code', 'city', 'is_primary', 'detected_from_ip')
    readonly_fields = ('detected_from_ip',)


class CustomerSatisfactionInline(admin.TabularInline):
    """Inline admin for customer satisfaction records"""
    model = CustomerSatisfaction
    extra = 0
    fields = ('satisfaction_level', 'status', 'would_recommend', 'created_at')
    readonly_fields = ('created_at',)
    can_delete = False


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    """Admin for Customer model with comprehensive management"""

    inlines = [CustomerLocationInline, CustomerSatisfactionInline]

    list_display = (
        'customer_number',
        'full_name_display',
        'email',
        'customer_type',
        'payment_status_badge',
        'agent_status_badge',
        'referred_by_display',
        'school_display',
        'is_active',
        'created_at',
    )

    list_filter = (
        'customer_type',
        'payment_status',
        'is_active',
        'agent_application_status',
        'wants_to_become_agent',
        'country',
        'school',
        'created_at',
    )

    search_fields = (
        'customer_number',
        'email',
        'first_name',
        'last_name',
        'phone',
        'student_id',
    )

    autocomplete_fields = (
        'user',
        'country',
        'region_1',
        'region_2',
        'school',
        'faculty',
        'specialization',
        'referred_by_agent',
        'parent_agent',
        'converted_to_agent',
    )

    ordering = ('-created_at',)

    list_per_page = 50

    date_hierarchy = 'created_at'

    readonly_fields = (
        'id',
        'converted_to_agent',
        'total_lifetime_value',
        'outstanding_balance',
        'created_at',
        'updated_at',
        'last_purchase_at',
        'agent_application_date',
    )

    fieldsets = (
        (_('Customer Identification'), {
            'fields': (
                'customer_number',
                'user',
                'first_name',
                'last_name',
                'email',
                'phone',
                'date_of_birth',
                'gender',
            )
        }),
        (_('Geographic Information'), {
            'fields': (
                'country',
                'region_1',
                'region_2',
                'city',
                'address',
                'postal_code',
                'latitude',
                'longitude',
            ),
            'classes': ('collapse',)
        }),
        (_('Educational/Organizational Affiliation'), {
            'fields': (
                'school',
                'faculty',
                'specialization',
                'student_id',
                'enrollment_year',
                'graduation_year',
            ),
            'classes': ('collapse',)
        }),
        (_('Referral Information'), {
            'fields': (
                'referred_by_agent',
                'parent_agent',
                'referral_path',
                'referral_level',
            )
        }),
        (_('Customer Categorization'), {
            'fields': (
                'customer_type',
                'customer_segment',
                'registration_source',
            )
        }),
        (_('Payment & Status'), {
            'fields': (
                'payment_status',
                'credit_limit',
                'outstanding_balance',
                'total_lifetime_value',
                'last_purchase_at',
                'is_active',
            )
        }),
        (_('Agent Application'), {
            'fields': (
                'wants_to_become_agent',
                'agent_application_status',
                'agent_application_date',
                'agent_application_notes',
                'converted_to_agent',
            ),
            'description': 'Customer application to become an agent'
        }),
        (_('Additional Information'), {
            'fields': (
                'imel_code',
                'ratebreach',
                'notes',
                'metadata',
            ),
            'classes': ('collapse',)
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at')
        }),
    )

    actions = [
        'approve_agent_applications',
        'convert_to_agents',
        'reject_agent_applications',
        'activate_customers',
        'deactivate_customers',
    ]

    def get_queryset(self, request):
        """Optimize queryset with select_related"""
        qs = super().get_queryset(request)
        return qs.select_related(
            'user',
            'country',
            'region_1',
            'region_2',
            'school',
            'faculty',
            'specialization',
            'referred_by_agent',
            'parent_agent',
            'converted_to_agent',
        )

    @admin.display(description='Full Name', ordering='first_name')
    def full_name_display(self, obj):
        """Display full name"""
        return obj.get_full_name()

    @admin.display(description='Payment Status')
    def payment_status_badge(self, obj):
        """Display payment status with color coding"""
        colors = {
            'active': 'green',
            'inactive': 'gray',
            'suspended': 'orange',
            'defaulted': 'red',
        }
        color = colors.get(obj.payment_status, 'black')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_payment_status_display()
        )

    @admin.display(description='Agent Application')
    def agent_status_badge(self, obj):
        """Display agent application status"""
        if obj.agent_application_status == 'converted':
            return format_html('<span style="color: green;">&#10004; Converted</span>')
        elif obj.agent_application_status == 'approved':
            return format_html('<span style="color: blue;">&#10004; Approved</span>')
        elif obj.agent_application_status == 'pending':
            return format_html('<span style="color: orange;">&#8987; Pending</span>')
        elif obj.agent_application_status == 'under_review':
            return format_html('<span style="color: orange;">&#128270; Under Review</span>')
        elif obj.agent_application_status == 'rejected':
            return format_html('<span style="color: red;">&#10008; Rejected</span>')
        return '-'

    @admin.display(description='Referred By', ordering='referred_by_agent')
    def referred_by_display(self, obj):
        """Display referring agent"""
        if obj.referred_by_agent:
            url = reverse('admin:agents_agent_change', args=[obj.referred_by_agent.pk])
            return format_html('<a href="{}">{}</a>', url, obj.referred_by_agent.agent_code)
        return '-'

    @admin.display(description='School', ordering='school')
    def school_display(self, obj):
        """Display school name"""
        return obj.school.school_name if obj.school else '-'

    @admin.action(description='Approve agent applications')
    def approve_agent_applications(self, request, queryset):
        """Approve customer agent applications"""
        updated = 0
        for customer in queryset.filter(agent_application_status__in=['pending', 'under_review']):
            success, message = customer.approve_agent_application(approved_by=request.user)
            if success:
                updated += 1

        self.message_user(
            request,
            f'{updated} agent application(s) approved successfully.'
        )

    @admin.action(description='Convert to agents')
    def convert_to_agents(self, request, queryset):
        """Convert approved customers to agents"""
        converted = 0
        errors = []

        for customer in queryset.filter(agent_application_status='approved', converted_to_agent__isnull=True):
            success, message, agent = customer.convert_to_agent(approved_by=request.user)
            if success:
                converted += 1
            else:
                errors.append(f"{customer.customer_number}: {message}")

        if converted:
            self.message_user(
                request,
                f'{converted} customer(s) successfully converted to agents.'
            )

        if errors:
            self.message_user(
                request,
                f"Errors: {'; '.join(errors[:5])}",
                level='warning'
            )

    @admin.action(description='Reject agent applications')
    def reject_agent_applications(self, request, queryset):
        """Reject customer agent applications"""
        updated = 0
        for customer in queryset.filter(agent_application_status__in=['pending', 'under_review']):
            success, message = customer.reject_agent_application(reason='Rejected by admin')
            if success:
                updated += 1

        self.message_user(
            request,
            f'{updated} agent application(s) rejected.'
        )

    @admin.action(description='Activate selected customers')
    def activate_customers(self, request, queryset):
        """Activate customers"""
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} customer(s) activated.')

    @admin.action(description='Deactivate selected customers')
    def deactivate_customers(self, request, queryset):
        """Deactivate customers"""
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} customer(s) deactivated.')


@admin.register(CustomerLocation)
class CustomerLocationAdmin(admin.ModelAdmin):
    """Admin for CustomerLocation model"""

    list_display = (
        'customer_display',
        'location_type',
        'country_code',
        'city',
        'is_primary',
        'detected_from_ip',
        'created_at',
    )

    list_filter = (
        'location_type',
        'is_primary',
        'country_code',
        'created_at',
    )

    search_fields = (
        'customer__customer_number',
        'customer__email',
        'customer__first_name',
        'customer__last_name',
        'country_code',
        'city',
    )

    autocomplete_fields = ('customer',)

    ordering = ('-created_at',)

    list_per_page = 50

    readonly_fields = ('created_at', 'updated_at', 'detected_at')

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related('customer')

    @admin.display(description='Customer', ordering='customer')
    def customer_display(self, obj):
        """Display customer"""
        url = reverse('admin:customers_customer_change', args=[obj.customer.pk])
        return format_html('<a href="{}">{}</a>', url, obj.customer.get_full_name())


@admin.register(CustomerSatisfaction)
class CustomerSatisfactionAdmin(admin.ModelAdmin):
    """Admin for CustomerSatisfaction model"""

    list_display = (
        'customer_display',
        'satisfaction_level',
        'status',
        'would_recommend',
        'responded_by_display',
        'created_at',
    )

    list_filter = (
        'satisfaction_level',
        'status',
        'would_recommend',
        'created_at',
    )

    search_fields = (
        'customer__customer_number',
        'customer__email',
        'customer__first_name',
        'customer__last_name',
        'feedback_text',
    )

    autocomplete_fields = ('customer', 'transaction', 'responded_by')

    ordering = ('-created_at',)

    list_per_page = 50

    date_hierarchy = 'created_at'

    readonly_fields = ('created_at',)

    fieldsets = (
        (_('Customer Information'), {
            'fields': ('customer', 'transaction')
        }),
        (_('Satisfaction Metrics'), {
            'fields': (
                'satisfaction_level',
                'service_quality',
                'value_for_money',
                'would_recommend',
            )
        }),
        (_('Feedback'), {
            'fields': (
                'feedback_text',
                'feedback_category',
            )
        }),
        (_('Response'), {
            'fields': (
                'status',
                'responded_by',
                'responded_at',
                'response_text',
            )
        }),
        (_('Metadata'), {
            'fields': ('created_at',)
        }),
    )

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related('customer', 'transaction', 'responded_by')

    @admin.display(description='Customer', ordering='customer')
    def customer_display(self, obj):
        """Display customer"""
        url = reverse('admin:customers_customer_change', args=[obj.customer.pk])
        return format_html('<a href="{}">{}</a>', url, obj.customer.get_full_name())

    @admin.display(description='Responded By')
    def responded_by_display(self, obj):
        """Display who responded"""
        if obj.responded_by:
            return obj.responded_by.get_full_name() or obj.responded_by.email
        return '-'
