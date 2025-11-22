"""
Admin configuration for Users app
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from .models import User, Role, UserRole


class UserRoleInline(admin.TabularInline):
    """Inline admin for user roles"""
    model = UserRole
    fk_name = 'user'  # Specify which FK to use since there are multiple FKs to User
    extra = 1
    fields = ('role', 'assigned_at', 'assigned_by')
    readonly_fields = ('assigned_at',)
    autocomplete_fields = ('role', 'assigned_by')


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin for User model with comprehensive management"""

    inlines = [UserRoleInline]

    list_display = (
        'email',
        'full_name_display',
        'is_staff',
        'is_active',
        'is_verified',
        'verification_badge',
        'failed_login_attempts',
        'created_at',
    )

    list_filter = (
        'is_staff',
        'is_superuser',
        'is_active',
        'is_verified',
        'created_at',
        'last_login',
    )

    search_fields = (
        'email',
        'first_name',
        'last_name',
        'phone',
    )

    ordering = ('-created_at',)

    list_per_page = 50

    date_hierarchy = 'created_at'

    readonly_fields = (
        'id',
        'email_verification_token',
        'email_verification_sent_at',
        'email_verified_at',
        'last_login',
        'created_at',
        'updated_at',
        'account_status_display',
    )

    fieldsets = (
        (_('Login Credentials'), {
            'fields': ('email', 'password')
        }),
        (_('Personal Information'), {
            'fields': ('first_name', 'last_name', 'phone', 'avatar_url')
        }),
        (_('Preferences'), {
            'fields': ('timezone', 'language'),
            'classes': ('collapse',)
        }),
        (_('Permissions'), {
            'fields': (
                'is_active',
                'is_staff',
                'is_superuser',
                'is_verified',
                'groups',
                'user_permissions',
            )
        }),
        (_('Security & Verification'), {
            'fields': (
                'account_status_display',
                'email_verification_token',
                'email_verification_sent_at',
                'email_verified_at',
                'failed_login_attempts',
                'account_locked_until',
                'last_password_change',
            ),
            'classes': ('collapse',)
        }),
        (_('Important Dates'), {
            'fields': ('last_login', 'created_at', 'updated_at')
        }),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'email',
                'first_name',
                'last_name',
                'password1',
                'password2',
                'is_staff',
                'is_active',
            )
        }),
    )

    actions = [
        'verify_users',
        'activate_users',
        'deactivate_users',
        'reset_failed_logins',
    ]

    def get_queryset(self, request):
        """Optimize queryset with prefetch_related"""
        qs = super().get_queryset(request)
        return qs.select_related().prefetch_related('user_roles__role')

    @admin.display(description='Full Name', ordering='first_name')
    def full_name_display(self, obj):
        """Display full name"""
        return obj.get_full_name() or '-'

    @admin.display(description='Verified', boolean=True)
    def verification_badge(self, obj):
        """Display verification status as badge"""
        return obj.is_verified

    @admin.display(description='Account Status')
    def account_status_display(self, obj):
        """Display account status with visual indicators"""
        if obj.account_locked_until and obj.account_locked_until > timezone.now():
            return format_html(
                '<span style="color: red; font-weight: bold;">&#128274; LOCKED until {}</span>',
                obj.account_locked_until.strftime('%Y-%m-%d %H:%M')
            )
        elif not obj.is_active:
            return format_html('<span style="color: orange;">&#9888; Inactive</span>')
        elif not obj.is_verified:
            return format_html('<span style="color: blue;">&#9993; Unverified</span>')
        else:
            return format_html('<span style="color: green;">&#10004; Active</span>')

    @admin.action(description='Verify selected users')
    def verify_users(self, request, queryset):
        """Mark users as verified"""
        updated = queryset.update(
            is_verified=True,
            email_verified_at=timezone.now()
        )
        self.message_user(
            request,
            f'{updated} user(s) were successfully verified.'
        )

    @admin.action(description='Activate selected users')
    def activate_users(self, request, queryset):
        """Activate users"""
        updated = queryset.update(is_active=True)
        self.message_user(
            request,
            f'{updated} user(s) were successfully activated.'
        )

    @admin.action(description='Deactivate selected users')
    def deactivate_users(self, request, queryset):
        """Deactivate users"""
        updated = queryset.update(is_active=False)
        self.message_user(
            request,
            f'{updated} user(s) were successfully deactivated.'
        )

    @admin.action(description='Reset failed login attempts')
    def reset_failed_logins(self, request, queryset):
        """Reset failed login attempts"""
        updated = queryset.update(
            failed_login_attempts=0,
            account_locked_until=None
        )
        self.message_user(
            request,
            f'Failed login attempts reset for {updated} user(s).'
        )


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    """Admin for Role model"""

    list_display = (
        'name',
        'slug',
        'user_count',
        'created_at',
    )

    list_filter = ('created_at',)

    search_fields = ('name', 'slug', 'description')

    ordering = ('name',)

    list_per_page = 50

    readonly_fields = ('created_at',)

    fieldsets = (
        (None, {
            'fields': ('name', 'slug', 'description')
        }),
        (_('Permissions'), {
            'fields': ('permissions',),
            'description': 'JSON object defining role permissions'
        }),
        (_('Metadata'), {
            'fields': ('created_at',)
        }),
    )

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.prefetch_related('user_roles')

    @admin.display(description='Users', ordering='user_count')
    def user_count(self, obj):
        """Display count of users with this role"""
        count = obj.user_roles.count()
        return format_html(
            '<a href="{}?role__id__exact={}">{} users</a>',
            reverse('admin:users_userrole_changelist'),
            obj.id,
            count
        )


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    """Admin for UserRole model"""

    list_display = (
        'user_email',
        'role',
        'assigned_at',
        'assigned_by_display',
    )

    list_filter = (
        'role',
        'assigned_at',
    )

    search_fields = (
        'user__email',
        'user__first_name',
        'user__last_name',
        'role__name',
    )

    autocomplete_fields = ('user', 'role', 'assigned_by')

    ordering = ('-assigned_at',)

    list_per_page = 50

    date_hierarchy = 'assigned_at'

    readonly_fields = ('assigned_at',)

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related('user', 'role', 'assigned_by')

    @admin.display(description='User Email', ordering='user__email')
    def user_email(self, obj):
        """Display user email"""
        return obj.user.email

    @admin.display(description='Assigned By')
    def assigned_by_display(self, obj):
        """Display who assigned the role"""
        if obj.assigned_by:
            return obj.assigned_by.get_full_name() or obj.assigned_by.email
        return '-'
