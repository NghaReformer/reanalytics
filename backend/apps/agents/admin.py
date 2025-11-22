"""
Admin configuration for Agents app
"""

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.urls import reverse
from .models import Agent, AgentRelationship


@admin.register(Agent)
class AgentAdmin(admin.ModelAdmin):
    """Admin for Agent model with hierarchy management"""

    list_display = (
        'agent_code',
        'full_name_display',
        'email',
        'parent_agent_display',
        'status_badge',
        'verification_badge',
        'tier_level',
        'country_display',
        'created_at',
    )

    list_filter = (
        'status',
        'verification_status',
        'tier_level',
        'country',
        'created_at',
        'verified_at',
        'approved_at',
    )

    search_fields = (
        'agent_code',
        'email',
        'first_name',
        'last_name',
        'phone',
        'referral_link_slug',
    )

    autocomplete_fields = (
        'user',
        'parent_agent',
        'country',
        'region',
        'verified_by',
        'approved_by',
    )

    ordering = ('-created_at',)

    list_per_page = 50

    date_hierarchy = 'created_at'

    readonly_fields = (
        'id',
        'agent_code',
        'referral_link_slug',
        'tier_level',
        'created_at',
        'updated_at',
        'verified_at',
        'approved_at',
    )

    fieldsets = (
        (_('Agent Identification'), {
            'fields': (
                'agent_code',
                'user',
                'first_name',
                'last_name',
                'email',
                'phone',
            )
        }),
        (_('Geographic Information'), {
            'fields': (
                'country',
                'region',
                'city',
                'address',
            ),
            'classes': ('collapse',)
        }),
        (_('Agent Hierarchy'), {
            'fields': (
                'parent_agent',
                'tier_level',
                'referral_link_slug',
            ),
            'description': 'Agent network and referral structure'
        }),
        (_('Status'), {
            'fields': (
                'status',
                'verification_status',
            )
        }),
        (_('Payment Information'), {
            'fields': (
                'payment_email',
                'payment_method',
                'paypal_email',
                'stripe_account_id',
                'bank_account_info_encrypted',
            ),
            'classes': ('collapse',),
            'description': 'Payment details for commission payouts'
        }),
        (_('Tax & Compliance'), {
            'fields': (
                'tax_id',
                'tax_country',
            ),
            'classes': ('collapse',)
        }),
        (_('Verification'), {
            'fields': (
                'verification_documents',
                'verified_at',
                'verified_by',
            ),
            'classes': ('collapse',)
        }),
        (_('Approval'), {
            'fields': (
                'approved_by',
                'approved_at',
                'rejection_reason',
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

    actions = [
        'verify_agents',
        'approve_agents',
        'activate_agents',
        'suspend_agents',
    ]

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related(
            'user',
            'parent_agent',
            'country',
            'region',
            'verified_by',
            'approved_by',
        )

    @admin.display(description='Full Name', ordering='first_name')
    def full_name_display(self, obj):
        """Display full name"""
        return f"{obj.first_name} {obj.last_name}".strip() or obj.email

    @admin.display(description='Parent Agent', ordering='parent_agent')
    def parent_agent_display(self, obj):
        """Display parent agent with link"""
        if obj.parent_agent:
            url = reverse('admin:agents_agent_change', args=[obj.parent_agent.pk])
            return format_html('<a href="{}">{}</a>', url, obj.parent_agent.agent_code)
        return '-'

    @admin.display(description='Status')
    def status_badge(self, obj):
        """Display status with color coding"""
        colors = {
            'pending': 'orange',
            'active': 'green',
            'suspended': 'red',
            'terminated': 'gray',
        }
        color = colors.get(obj.status, 'black')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display()
        )

    @admin.display(description='Verification')
    def verification_badge(self, obj):
        """Display verification status"""
        colors = {
            'unverified': 'gray',
            'pending': 'orange',
            'verified': 'green',
            'rejected': 'red',
        }
        color = colors.get(obj.verification_status, 'black')
        return format_html(
            '<span style="color: {};">{}</span>',
            color,
            obj.get_verification_status_display()
        )

    @admin.display(description='Country', ordering='country')
    def country_display(self, obj):
        """Display country"""
        return obj.country.country_name if obj.country else '-'

    @admin.action(description='Verify selected agents')
    def verify_agents(self, request, queryset):
        """Verify agents"""
        from django.utils import timezone
        updated = queryset.filter(verification_status='pending').update(
            verification_status='verified',
            verified_at=timezone.now(),
            verified_by=request.user
        )
        self.message_user(request, f'{updated} agent(s) verified successfully.')

    @admin.action(description='Approve selected agents')
    def approve_agents(self, request, queryset):
        """Approve agents"""
        from django.utils import timezone
        updated = queryset.filter(status='pending').update(
            status='active',
            approved_at=timezone.now(),
            approved_by=request.user
        )
        self.message_user(request, f'{updated} agent(s) approved and activated.')

    @admin.action(description='Activate selected agents')
    def activate_agents(self, request, queryset):
        """Activate agents"""
        updated = queryset.update(status='active')
        self.message_user(request, f'{updated} agent(s) activated.')

    @admin.action(description='Suspend selected agents')
    def suspend_agents(self, request, queryset):
        """Suspend agents"""
        updated = queryset.update(status='suspended')
        self.message_user(request, f'{updated} agent(s) suspended.')


@admin.register(AgentRelationship)
class AgentRelationshipAdmin(admin.ModelAdmin):
    """Admin for AgentRelationship model"""

    list_display = (
        'agent_display',
        'parent_agent_display',
        'level',
        'established_at',
    )

    list_filter = (
        'level',
        'established_at',
    )

    search_fields = (
        'agent__agent_code',
        'agent__email',
        'parent_agent__agent_code',
        'parent_agent__email',
    )

    autocomplete_fields = ('agent', 'parent_agent')

    ordering = ('-established_at',)

    list_per_page = 50

    date_hierarchy = 'established_at'

    readonly_fields = ('established_at',)

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related('agent', 'parent_agent')

    @admin.display(description='Agent', ordering='agent')
    def agent_display(self, obj):
        """Display agent"""
        url = reverse('admin:agents_agent_change', args=[obj.agent.pk])
        return format_html('<a href="{}">{}</a>', url, obj.agent.agent_code)

    @admin.display(description='Parent Agent', ordering='parent_agent')
    def parent_agent_display(self, obj):
        """Display parent agent"""
        url = reverse('admin:agents_agent_change', args=[obj.parent_agent.pk])
        return format_html('<a href="{}">{}</a>', url, obj.parent_agent.agent_code)
