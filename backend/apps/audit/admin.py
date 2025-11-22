"""
Django admin interface for audit logs.

Provides comprehensive admin interface for viewing, searching, and
filtering audit logs. All audit logs are read-only.
"""
from django.contrib import admin
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.urls import reverse
from django.db.models import Q, Count
from django.utils import timezone
from datetime import timedelta
import json

from apps.audit.models import AuditLog, DataAccessLog, AuditLogArchive
from apps.audit.filters import (
    AuditActionFilter,
    AuditSeverityFilter,
    AuditSuccessFilter,
    AuditReviewedFilter,
    DateRangeFilter,
)


class ReadOnlyAdminMixin:
    """Mixin to make admin interface read-only."""

    def has_add_permission(self, request):
        """Disable adding audit logs manually."""
        return False

    def has_change_permission(self, request, obj=None):
        """Allow viewing but not editing."""
        return True

    def has_delete_permission(self, request, obj=None):
        """Disable deleting audit logs."""
        return False

    def get_readonly_fields(self, request, obj=None):
        """Make all fields read-only."""
        if obj:
            return [f.name for f in obj._meta.fields]
        return []


@admin.register(AuditLog)
class AuditLogAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    """Admin interface for audit logs."""

    list_display = [
        'timestamp',
        'colored_severity',
        'action_display',
        'user_link',
        'resource_link',
        'success_icon',
        'ip_address',
        'reviewed_icon',
    ]

    list_filter = [
        AuditSeverityFilter,
        AuditActionFilter,
        AuditSuccessFilter,
        AuditReviewedFilter,
        DateRangeFilter,
        'resource_type',
    ]

    search_fields = [
        'user__email',
        'user_email',
        'action',
        'resource_id',
        'resource_repr',
        'ip_address',
        'error_message',
    ]

    date_hierarchy = 'timestamp'

    ordering = ['-timestamp']

    fieldsets = (
        ('Event Information', {
            'fields': (
                'id',
                'timestamp',
                'action',
                'severity',
                'success',
                'error_message',
            )
        }),
        ('User Information', {
            'fields': (
                'user',
                'user_email',
                'ip_address',
                'user_agent',
            )
        }),
        ('Resource Information', {
            'fields': (
                'resource_type',
                'resource_id',
                'resource_repr',
            )
        }),
        ('Request Context', {
            'fields': (
                'request_method',
                'request_path',
                'request_body',
            ),
            'classes': ('collapse',),
        }),
        ('Change Tracking', {
            'fields': (
                'formatted_changes',
                'formatted_old_values',
                'formatted_new_values',
            ),
            'classes': ('collapse',),
        }),
        ('Metadata', {
            'fields': (
                'formatted_metadata',
            ),
            'classes': ('collapse',),
        }),
        ('Review Information', {
            'fields': (
                'reviewed',
                'reviewed_by',
                'reviewed_at',
                'review_notes',
            ),
            'classes': ('collapse',),
        }),
    )

    readonly_fields = [
        'id',
        'timestamp',
        'action',
        'severity',
        'success',
        'error_message',
        'user',
        'user_email',
        'ip_address',
        'user_agent',
        'resource_type',
        'resource_id',
        'resource_repr',
        'request_method',
        'request_path',
        'request_body',
        'formatted_changes',
        'formatted_old_values',
        'formatted_new_values',
        'formatted_metadata',
        'reviewed',
        'reviewed_by',
        'reviewed_at',
        'review_notes',
    ]

    actions = [
        'mark_as_reviewed',
        'export_as_json',
        'export_as_csv',
    ]

    list_per_page = 50

    def get_queryset(self, request):
        """Optimize queryset with select_related."""
        qs = super().get_queryset(request)
        return qs.select_related('user', 'reviewed_by')

    # ========================================================================
    # Display Methods
    # ========================================================================

    def colored_severity(self, obj):
        """Display severity with color coding."""
        colors = {
            'info': '#2196F3',
            'warning': '#FF9800',
            'error': '#F44336',
            'critical': '#9C27B0',
        }
        color = colors.get(obj.severity, '#666')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_severity_display()
        )
    colored_severity.short_description = 'Severity'
    colored_severity.admin_order_field = 'severity'

    def action_display(self, obj):
        """Display action with better formatting."""
        return obj.get_action_display()
    action_display.short_description = 'Action'
    action_display.admin_order_field = 'action'

    def user_link(self, obj):
        """Display user with link to user admin."""
        if obj.user:
            url = reverse('admin:users_user_change', args=[obj.user.pk])
            return format_html('<a href="{}">{}</a>', url, obj.user_email)
        return obj.user_email or 'System'
    user_link.short_description = 'User'
    user_link.admin_order_field = 'user_email'

    def resource_link(self, obj):
        """Display resource with link if possible."""
        if obj.resource_type and obj.resource_id:
            # Try to create admin link
            try:
                app_label = self._get_app_label(obj.resource_type)
                url = reverse(
                    f'admin:{app_label}_{obj.resource_type}_change',
                    args=[obj.resource_id]
                )
                return format_html(
                    '<a href="{}">{}</a>',
                    url,
                    obj.resource_repr or f"{obj.resource_type} #{obj.resource_id}"
                )
            except Exception:
                return obj.resource_repr or f"{obj.resource_type} #{obj.resource_id}"
        return '-'
    resource_link.short_description = 'Resource'

    def success_icon(self, obj):
        """Display success/failure icon."""
        if obj.success:
            return format_html(
                '<span style="color: green; font-size: 16px;">✓</span>'
            )
        else:
            return format_html(
                '<span style="color: red; font-size: 16px;">✗</span>'
            )
    success_icon.short_description = 'Success'
    success_icon.admin_order_field = 'success'

    def reviewed_icon(self, obj):
        """Display reviewed status icon."""
        if obj.reviewed:
            return format_html(
                '<span style="color: green;" title="Reviewed by {} on {}">✓</span>',
                obj.reviewed_by,
                obj.reviewed_at.strftime('%Y-%m-%d %H:%M') if obj.reviewed_at else ''
            )
        else:
            return format_html(
                '<span style="color: gray;">-</span>'
            )
    reviewed_icon.short_description = 'Reviewed'
    reviewed_icon.admin_order_field = 'reviewed'

    def formatted_changes(self, obj):
        """Display changes in a formatted table."""
        if not obj.changes:
            return '-'

        html = '<table style="width: 100%; border-collapse: collapse;">'
        html += '<tr><th style="text-align: left; border-bottom: 1px solid #ddd;">Field</th>'
        html += '<th style="text-align: left; border-bottom: 1px solid #ddd;">Old Value</th>'
        html += '<th style="text-align: left; border-bottom: 1px solid #ddd;">New Value</th></tr>'

        for field, change in obj.changes.items():
            old = change.get('old', '-')
            new = change.get('new', '-')
            html += f'<tr><td style="padding: 5px;"><strong>{field}</strong></td>'
            html += f'<td style="padding: 5px; color: #F44336;">{old}</td>'
            html += f'<td style="padding: 5px; color: #4CAF50;">{new}</td></tr>'

        html += '</table>'
        return mark_safe(html)
    formatted_changes.short_description = 'Changes'

    def formatted_old_values(self, obj):
        """Display old values in formatted JSON."""
        if not obj.old_values:
            return '-'
        return mark_safe(
            f'<pre style="background: #f5f5f5; padding: 10px; border-radius: 4px;">'
            f'{json.dumps(obj.old_values, indent=2)}</pre>'
        )
    formatted_old_values.short_description = 'Old Values'

    def formatted_new_values(self, obj):
        """Display new values in formatted JSON."""
        if not obj.new_values:
            return '-'
        return mark_safe(
            f'<pre style="background: #f5f5f5; padding: 10px; border-radius: 4px;">'
            f'{json.dumps(obj.new_values, indent=2)}</pre>'
        )
    formatted_new_values.short_description = 'New Values'

    def formatted_metadata(self, obj):
        """Display metadata in formatted JSON."""
        if not obj.metadata:
            return '-'
        return mark_safe(
            f'<pre style="background: #f5f5f5; padding: 10px; border-radius: 4px;">'
            f'{json.dumps(obj.metadata, indent=2)}</pre>'
        )
    formatted_metadata.short_description = 'Metadata'

    # ========================================================================
    # Actions
    # ========================================================================

    def mark_as_reviewed(self, request, queryset):
        """Mark selected audit logs as reviewed."""
        count = queryset.filter(reviewed=False).update(
            reviewed=True,
            reviewed_by=request.user,
            reviewed_at=timezone.now()
        )
        self.message_user(request, f'{count} audit logs marked as reviewed.')
    mark_as_reviewed.short_description = 'Mark selected as reviewed'

    def export_as_json(self, request, queryset):
        """Export selected audit logs as JSON."""
        from django.http import JsonResponse
        import datetime

        def json_serial(obj):
            """JSON serializer for objects not serializable by default."""
            if isinstance(obj, (datetime.datetime, datetime.date)):
                return obj.isoformat()
            raise TypeError(f"Type {type(obj)} not serializable")

        data = []
        for log in queryset:
            data.append({
                'id': str(log.id),
                'timestamp': log.timestamp.isoformat(),
                'action': log.action,
                'user_email': log.user_email,
                'ip_address': log.ip_address,
                'resource_type': log.resource_type,
                'resource_id': log.resource_id,
                'success': log.success,
                'severity': log.severity,
                'changes': log.changes,
                'metadata': log.metadata,
            })

        response = JsonResponse(data, safe=False, json_dumps_params={'default': json_serial})
        response['Content-Disposition'] = 'attachment; filename="audit_logs.json"'
        return response
    export_as_json.short_description = 'Export selected as JSON'

    def export_as_csv(self, request, queryset):
        """Export selected audit logs as CSV."""
        import csv
        from django.http import HttpResponse

        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="audit_logs.csv"'

        writer = csv.writer(response)
        writer.writerow([
            'Timestamp', 'Action', 'User', 'IP Address', 'Resource Type',
            'Resource ID', 'Success', 'Severity', 'Error Message'
        ])

        for log in queryset:
            writer.writerow([
                log.timestamp,
                log.get_action_display(),
                log.user_email,
                log.ip_address,
                log.resource_type,
                log.resource_id,
                log.success,
                log.severity,
                log.error_message,
            ])

        return response
    export_as_csv.short_description = 'Export selected as CSV'

    # ========================================================================
    # Helper Methods
    # ========================================================================

    def _get_app_label(self, resource_type):
        """Get app label from resource type."""
        # Map resource types to app labels
        mapping = {
            'transaction': 'transactions',
            'commission': 'commissions',
            'agent': 'agents',
            'customer': 'customers',
            'payout': 'payments',
            'subscription': 'subscriptions',
            'user': 'users',
        }
        return mapping.get(resource_type, 'core')


@admin.register(DataAccessLog)
class DataAccessLogAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    """Admin interface for data access logs."""

    list_display = [
        'timestamp',
        'user_link',
        'access_type',
        'resource_type',
        'resource_repr',
        'fields_count',
        'ip_address',
    ]

    list_filter = [
        'access_type',
        'resource_type',
        DateRangeFilter,
    ]

    search_fields = [
        'user__email',
        'user_email',
        'resource_id',
        'resource_repr',
        'ip_address',
        'reason',
    ]

    date_hierarchy = 'timestamp'

    ordering = ['-timestamp']

    fieldsets = (
        ('Access Information', {
            'fields': (
                'id',
                'timestamp',
                'access_type',
                'reason',
            )
        }),
        ('User Information', {
            'fields': (
                'user',
                'user_email',
                'ip_address',
            )
        }),
        ('Resource Information', {
            'fields': (
                'resource_type',
                'resource_id',
                'resource_repr',
                'formatted_fields_accessed',
            )
        }),
        ('Request Context', {
            'fields': (
                'request_path',
                'formatted_metadata',
            ),
            'classes': ('collapse',),
        }),
    )

    readonly_fields = [
        'id',
        'timestamp',
        'access_type',
        'reason',
        'user',
        'user_email',
        'ip_address',
        'resource_type',
        'resource_id',
        'resource_repr',
        'formatted_fields_accessed',
        'request_path',
        'formatted_metadata',
    ]

    list_per_page = 50

    def user_link(self, obj):
        """Display user with link."""
        if obj.user:
            url = reverse('admin:users_user_change', args=[obj.user.pk])
            return format_html('<a href="{}">{}</a>', url, obj.user_email)
        return obj.user_email or '-'
    user_link.short_description = 'User'

    def fields_count(self, obj):
        """Display count of accessed fields."""
        count = len(obj.fields_accessed) if obj.fields_accessed else 0
        return f'{count} fields'
    fields_count.short_description = 'Fields Accessed'

    def formatted_fields_accessed(self, obj):
        """Display accessed fields as list."""
        if not obj.fields_accessed:
            return '-'
        return mark_safe('<br>'.join(f'• {field}' for field in obj.fields_accessed))
    formatted_fields_accessed.short_description = 'Fields Accessed'

    def formatted_metadata(self, obj):
        """Display metadata in formatted JSON."""
        if not obj.metadata:
            return '-'
        return mark_safe(
            f'<pre style="background: #f5f5f5; padding: 10px; border-radius: 4px;">'
            f'{json.dumps(obj.metadata, indent=2)}</pre>'
        )
    formatted_metadata.short_description = 'Metadata'


@admin.register(AuditLogArchive)
class AuditLogArchiveAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    """Admin interface for archived audit logs."""

    list_display = [
        'timestamp',
        'action',
        'user_email',
        'resource_type',
        'severity',
        'archived_at',
    ]

    list_filter = [
        'severity',
        'action',
        'archived_at',
    ]

    search_fields = [
        'user_email',
        'action',
        'resource_id',
    ]

    date_hierarchy = 'timestamp'

    ordering = ['-timestamp']

    list_per_page = 100
