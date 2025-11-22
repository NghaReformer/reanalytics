"""
QuickBooks serializers for API endpoints
"""

from rest_framework import serializers
from django.utils import timezone

from .models import QuickBooksConnection, QuickBooksSyncLog, QuickBooksEntityMapping


class QuickBooksConnectionSerializer(serializers.ModelSerializer):
    """Serializer for QuickBooksConnection"""

    connected_by_name = serializers.SerializerMethodField()
    is_token_valid = serializers.SerializerMethodField()
    needs_refresh = serializers.SerializerMethodField()
    sync_enabled_entities = serializers.SerializerMethodField()

    class Meta:
        model = QuickBooksConnection
        fields = [
            'id',
            'realm_id',
            'company_name',
            'company_country',
            'company_currency',
            'environment',
            'status',
            'status_message',
            'last_sync_at',
            'last_sync_status',
            'last_sync_message',
            'next_sync_at',
            'total_syncs',
            'successful_syncs',
            'failed_syncs',
            'auto_sync_enabled',
            'sync_interval_minutes',
            'sync_direction',
            'sync_enabled_entities',
            'connected_by_name',
            'connected_at',
            'disconnected_at',
            'webhooks_enabled',
            'webhook_url',
            'last_error_at',
            'last_error_message',
            'error_count',
            'api_calls_today',
            'api_calls_reset_at',
            'is_token_valid',
            'needs_refresh',
            'access_token_expires_at',
            'refresh_token_expires_at',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'realm_id',
            'status',
            'last_sync_at',
            'last_sync_status',
            'total_syncs',
            'successful_syncs',
            'failed_syncs',
            'connected_at',
            'disconnected_at',
            'last_error_at',
            'api_calls_today',
            'api_calls_reset_at',
            'access_token_expires_at',
            'refresh_token_expires_at',
            'created_at',
            'updated_at',
        ]

    def get_connected_by_name(self, obj):
        """Get name of user who connected"""
        if obj.connected_by:
            return obj.connected_by.get_full_name()
        return None

    def get_is_token_valid(self, obj):
        """Check if access token is valid"""
        return not obj.is_token_expired()

    def get_needs_refresh(self, obj):
        """Check if token needs refresh"""
        return obj.needs_token_refresh()

    def get_sync_enabled_entities(self, obj):
        """Get list of enabled sync entities"""
        entities = []
        if obj.sync_customers:
            entities.append('customers')
        if obj.sync_products:
            entities.append('products')
        if obj.sync_invoices:
            entities.append('invoices')
        if obj.sync_payments:
            entities.append('payments')
        if obj.sync_transactions:
            entities.append('transactions')
        return entities


class QuickBooksConnectionStatusSerializer(serializers.Serializer):
    """Serializer for connection status summary"""

    is_connected = serializers.BooleanField()
    status = serializers.CharField()
    company_name = serializers.CharField(allow_blank=True)
    realm_id = serializers.CharField(allow_blank=True)
    environment = serializers.CharField()
    last_sync_at = serializers.DateTimeField(allow_null=True)
    last_sync_status = serializers.CharField(allow_blank=True)
    token_expires_at = serializers.DateTimeField(allow_null=True)
    token_expires_in_days = serializers.IntegerField(allow_null=True)
    auto_sync_enabled = serializers.BooleanField()
    sync_enabled_entities = serializers.ListField(child=serializers.CharField())
    total_syncs = serializers.IntegerField()
    successful_syncs = serializers.IntegerField()
    failed_syncs = serializers.IntegerField()
    success_rate = serializers.FloatField()


class QuickBooksSyncLogSerializer(serializers.ModelSerializer):
    """Serializer for QuickBooksSyncLog"""

    connection_name = serializers.SerializerMethodField()
    triggered_by_name = serializers.SerializerMethodField()
    duration_formatted = serializers.SerializerMethodField()
    total_entities_synced = serializers.SerializerMethodField()

    class Meta:
        model = QuickBooksSyncLog
        fields = [
            'id',
            'connection',
            'connection_name',
            'sync_type',
            'status',
            'started_at',
            'completed_at',
            'duration_seconds',
            'duration_formatted',
            'customers_synced',
            'products_synced',
            'invoices_synced',
            'payments_synced',
            'transactions_synced',
            'total_entities_synced',
            'errors_count',
            'errors',
            'summary',
            'details',
            'triggered_by',
            'triggered_by_name',
        ]
        read_only_fields = ['id', 'started_at']

    def get_connection_name(self, obj):
        """Get connection company name"""
        return obj.connection.company_name or obj.connection.realm_id

    def get_triggered_by_name(self, obj):
        """Get name of user who triggered sync"""
        if obj.triggered_by:
            return obj.triggered_by.get_full_name()
        return 'System'

    def get_duration_formatted(self, obj):
        """Get formatted duration string"""
        if obj.duration_seconds is None:
            return None
        minutes, seconds = divmod(obj.duration_seconds, 60)
        if minutes > 0:
            return f"{minutes}m {seconds}s"
        return f"{seconds}s"

    def get_total_entities_synced(self, obj):
        """Get total number of entities synced"""
        return (
            obj.customers_synced +
            obj.products_synced +
            obj.invoices_synced +
            obj.payments_synced +
            obj.transactions_synced
        )


class QuickBooksSyncTriggerSerializer(serializers.Serializer):
    """Serializer for triggering sync operations"""

    entity_types = serializers.ListField(
        child=serializers.ChoiceField(choices=[
            'customers',
            'products',
            'invoices',
            'payments',
            'transactions',
            'all'
        ]),
        required=False,
        default=['all'],
        help_text='Entity types to sync'
    )
    direction = serializers.ChoiceField(
        choices=['to_qb', 'from_qb', 'bidirectional'],
        required=False,
        allow_null=True,
        help_text='Sync direction (overrides connection default)'
    )
    force = serializers.BooleanField(
        default=False,
        help_text='Force sync even if recently synced'
    )

    def validate_entity_types(self, value):
        """Validate entity types"""
        if 'all' in value and len(value) > 1:
            raise serializers.ValidationError(
                "'all' cannot be combined with specific entity types"
            )
        return value


class QuickBooksEntityMappingSerializer(serializers.ModelSerializer):
    """Serializer for QuickBooksEntityMapping"""

    connection_name = serializers.SerializerMethodField()
    sync_age_hours = serializers.SerializerMethodField()

    class Meta:
        model = QuickBooksEntityMapping
        fields = [
            'id',
            'connection',
            'connection_name',
            'entity_type',
            'local_entity_type',
            'local_entity_id',
            'quickbooks_id',
            'quickbooks_type',
            'quickbooks_sync_token',
            'sync_direction',
            'last_synced_at',
            'sync_age_hours',
            'last_sync_status',
            'last_sync_message',
            'local_data_hash',
            'quickbooks_data_hash',
            'has_conflict',
            'conflict_detected_at',
            'conflict_resolution',
            'is_active',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'last_synced_at',
            'last_sync_status',
            'local_data_hash',
            'quickbooks_data_hash',
            'created_at',
            'updated_at',
        ]

    def get_connection_name(self, obj):
        """Get connection company name"""
        return obj.connection.company_name or obj.connection.realm_id

    def get_sync_age_hours(self, obj):
        """Get hours since last sync"""
        if obj.last_synced_at:
            delta = timezone.now() - obj.last_synced_at
            return round(delta.total_seconds() / 3600, 1)
        return None


class QuickBooksWebhookEventSerializer(serializers.Serializer):
    """Serializer for QuickBooks webhook events"""

    eventNotifications = serializers.ListField(
        child=serializers.DictField(),
        required=True,
        help_text='Array of event notification objects'
    )

    def validate_eventNotifications(self, value):
        """Validate event notifications structure"""
        for event in value:
            if 'realmId' not in event:
                raise serializers.ValidationError("Each event must have 'realmId'")

            if 'dataChangeEvent' not in event:
                raise serializers.ValidationError("Each event must have 'dataChangeEvent'")

            data_change = event['dataChangeEvent']
            if 'entities' not in data_change:
                raise serializers.ValidationError("dataChangeEvent must have 'entities'")

        return value


class QuickBooksConnectionUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating connection settings"""

    class Meta:
        model = QuickBooksConnection
        fields = [
            'company_name',
            'auto_sync_enabled',
            'sync_interval_minutes',
            'sync_direction',
            'sync_customers',
            'sync_products',
            'sync_invoices',
            'sync_payments',
            'sync_transactions',
            'webhooks_enabled',
            'config',
        ]

    def validate_sync_interval_minutes(self, value):
        """Validate sync interval"""
        if value < 15:
            raise serializers.ValidationError(
                "Sync interval must be at least 15 minutes"
            )
        if value > 1440:
            raise serializers.ValidationError(
                "Sync interval cannot exceed 24 hours (1440 minutes)"
            )
        return value


class QuickBooksSyncStatsSerializer(serializers.Serializer):
    """Serializer for sync statistics"""

    connection_id = serializers.UUIDField()
    company_name = serializers.CharField()
    total_syncs = serializers.IntegerField()
    successful_syncs = serializers.IntegerField()
    failed_syncs = serializers.IntegerField()
    success_rate = serializers.FloatField()
    last_sync_at = serializers.DateTimeField(allow_null=True)
    last_sync_status = serializers.CharField()
    entities_mapped = serializers.DictField()
    conflicts_count = serializers.IntegerField()
    api_calls_today = serializers.IntegerField()
    avg_sync_duration_seconds = serializers.IntegerField(allow_null=True)


class CustomerSyncSerializer(serializers.Serializer):
    """Serializer for customer sync request"""

    customer_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        help_text='Specific customer IDs to sync (if not provided, syncs all)'
    )
    direction = serializers.ChoiceField(
        choices=['to_qb', 'from_qb'],
        default='to_qb',
        help_text='Sync direction'
    )


class ProductSyncSerializer(serializers.Serializer):
    """Serializer for product sync request"""

    product_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        help_text='Specific product IDs to sync (if not provided, syncs all)'
    )
    direction = serializers.ChoiceField(
        choices=['to_qb', 'from_qb'],
        default='to_qb',
        help_text='Sync direction'
    )


class InvoiceSyncSerializer(serializers.Serializer):
    """Serializer for invoice sync request"""

    transaction_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        help_text='Specific transaction IDs to create invoices for'
    )
    include_payments = serializers.BooleanField(
        default=True,
        help_text='Also record payments for completed transactions'
    )
    date_from = serializers.DateField(
        required=False,
        help_text='Start date for transactions to sync'
    )
    date_to = serializers.DateField(
        required=False,
        help_text='End date for transactions to sync'
    )


class ConnectionTestResultSerializer(serializers.Serializer):
    """Serializer for connection test results"""

    success = serializers.BooleanField()
    company_name = serializers.CharField(required=False)
    company_id = serializers.CharField(required=False)
    environment = serializers.CharField(required=False)
    error = serializers.CharField(required=False)
    timestamp = serializers.DateTimeField()
