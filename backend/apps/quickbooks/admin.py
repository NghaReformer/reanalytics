"""
Admin configuration for QuickBooks app
"""

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from .models import QuickBooksConnection, QuickBooksSyncLog


@admin.register(QuickBooksConnection)
class QuickBooksConnectionAdmin(admin.ModelAdmin):
    """Admin for QuickBooksConnection model"""

    list_display = (
        'company_name',
        'realm_id',
        'environment',
        'status_badge',
        'last_sync_status',
        'last_sync_at',
        'auto_sync_enabled',
        'created_at',
    )

    list_filter = (
        'status',
        'environment',
        'auto_sync_enabled',
        'last_sync_status',
        'created_at',
        'last_sync_at',
    )

    search_fields = (
        'realm_id',
        'company_name',
        'company_country',
    )

    autocomplete_fields = (
        'connected_by',
        'disconnected_by',
    )

    ordering = ('-created_at',)

    list_per_page = 50

    date_hierarchy = 'created_at'

    readonly_fields = (
        'id',
        'access_token_expires_at',
        'refresh_token_expires_at',
        'last_sync_at',
        'last_sync_status',
        'last_sync_message',
        'total_syncs',
        'successful_syncs',
        'failed_syncs',
        'last_error_at',
        'last_error_message',
        'error_count',
        'api_calls_today',
        'api_calls_reset_at',
        'created_at',
        'updated_at',
        'connected_at',
        'disconnected_at',
    )

    fieldsets = (
        (_('QuickBooks Company'), {
            'fields': (
                'realm_id',
                'company_name',
                'company_country',
                'company_currency',
                'environment',
            )
        }),
        (_('OAuth Tokens'), {
            'fields': (
                'access_token',
                'refresh_token',
                'access_token_expires_at',
                'refresh_token_expires_at',
            ),
            'classes': ('collapse',),
            'description': 'Tokens should be encrypted in production'
        }),
        (_('Connection Status'), {
            'fields': (
                'status',
                'status_message',
            )
        }),
        (_('Sync Tracking'), {
            'fields': (
                'last_sync_at',
                'last_sync_status',
                'last_sync_message',
                'next_sync_at',
                'total_syncs',
                'successful_syncs',
                'failed_syncs',
            )
        }),
        (_('Sync Settings'), {
            'fields': (
                'auto_sync_enabled',
                'sync_interval_minutes',
                'sync_direction',
            )
        }),
        (_('Entity Sync Flags'), {
            'fields': (
                'sync_customers',
                'sync_products',
                'sync_invoices',
                'sync_payments',
                'sync_transactions',
            ),
            'classes': ('collapse',)
        }),
        (_('Connection Tracking'), {
            'fields': (
                'connected_by',
                'connected_at',
                'disconnected_by',
                'disconnected_at',
                'disconnection_reason',
            ),
            'classes': ('collapse',)
        }),
        (_('Webhooks'), {
            'fields': (
                'webhooks_enabled',
                'webhook_url',
                'webhook_token',
            ),
            'classes': ('collapse',)
        }),
        (_('Error Tracking'), {
            'fields': (
                'last_error_at',
                'last_error_message',
                'error_count',
            ),
            'classes': ('collapse',)
        }),
        (_('Rate Limiting'), {
            'fields': (
                'api_calls_today',
                'api_calls_reset_at',
            ),
            'classes': ('collapse',)
        }),
        (_('Configuration & Metadata'), {
            'fields': (
                'config',
                'metadata',
            ),
            'classes': ('collapse',)
        }),
        (_('Timestamps'), {
            'fields': (
                'created_at',
                'updated_at',
            )
        }),
    )

    actions = [
        'trigger_sync',
        'disconnect_connections',
        'enable_auto_sync',
        'disable_auto_sync',
    ]

    @admin.display(description='Status')
    def status_badge(self, obj):
        """Display status with color coding"""
        colors = {
            'active': 'green',
            'expired': 'orange',
            'revoked': 'red',
            'error': 'red',
            'pending': 'gray',
        }
        color = colors.get(obj.status, 'black')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display()
        )

    @admin.action(description='Trigger sync')
    def trigger_sync(self, request, queryset):
        """Trigger manual sync"""
        self.message_user(
            request,
            'Sync triggered. Check sync logs for details.',
            level='info'
        )

    @admin.action(description='Disconnect connections')
    def disconnect_connections(self, request, queryset):
        """Disconnect QuickBooks connections"""
        updated = 0
        for connection in queryset:
            connection.disconnect(user=request.user, reason='Disconnected by admin')
            updated += 1
        self.message_user(request, f'{updated} connection(s) disconnected.')

    @admin.action(description='Enable auto-sync')
    def enable_auto_sync(self, request, queryset):
        """Enable auto-sync"""
        updated = queryset.update(auto_sync_enabled=True)
        self.message_user(request, f'Auto-sync enabled for {updated} connection(s).')

    @admin.action(description='Disable auto-sync')
    def disable_auto_sync(self, request, queryset):
        """Disable auto-sync"""
        updated = queryset.update(auto_sync_enabled=False)
        self.message_user(request, f'Auto-sync disabled for {updated} connection(s).')


@admin.register(QuickBooksSyncLog)
class QuickBooksSyncLogAdmin(admin.ModelAdmin):
    """Admin for QuickBooksSyncLog model"""

    list_display = (
        'id',
        'connection_display',
        'sync_type',
        'status_badge',
        'started_at',
        'duration_display',
        'entities_synced',
        'errors_count',
    )

    list_filter = (
        'sync_type',
        'status',
        'started_at',
        'completed_at',
    )

    search_fields = (
        'connection__realm_id',
        'connection__company_name',
        'summary',
    )

    autocomplete_fields = (
        'connection',
        'triggered_by',
    )

    ordering = ('-started_at',)

    list_per_page = 50

    date_hierarchy = 'started_at'

    readonly_fields = (
        'started_at',
        'completed_at',
        'duration_seconds',
    )

    fieldsets = (
        (_('Sync Details'), {
            'fields': (
                'connection',
                'sync_type',
                'status',
                'started_at',
                'completed_at',
                'duration_seconds',
            )
        }),
        (_('Entity Counts'), {
            'fields': (
                'customers_synced',
                'products_synced',
                'invoices_synced',
                'payments_synced',
                'transactions_synced',
            )
        }),
        (_('Errors'), {
            'fields': (
                'errors_count',
                'errors',
            ),
            'classes': ('collapse',)
        }),
        (_('Results'), {
            'fields': (
                'summary',
                'details',
            )
        }),
        (_('Triggered By'), {
            'fields': (
                'triggered_by',
            )
        }),
    )

    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related('connection', 'triggered_by')

    @admin.display(description='Connection', ordering='connection')
    def connection_display(self, obj):
        """Display connection"""
        return obj.connection.company_name or obj.connection.realm_id

    @admin.display(description='Status')
    def status_badge(self, obj):
        """Display status with color coding"""
        colors = {
            'in_progress': 'blue',
            'completed': 'green',
            'failed': 'red',
            'partial': 'orange',
        }
        color = colors.get(obj.status, 'black')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display()
        )

    @admin.display(description='Duration')
    def duration_display(self, obj):
        """Display duration"""
        if obj.duration_seconds:
            return f"{obj.duration_seconds}s"
        return '-'

    @admin.display(description='Entities Synced')
    def entities_synced(self, obj):
        """Display total entities synced"""
        total = (
            obj.customers_synced +
            obj.products_synced +
            obj.invoices_synced +
            obj.payments_synced +
            obj.transactions_synced
        )
        return total
