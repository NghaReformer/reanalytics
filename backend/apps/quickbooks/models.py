"""
QuickBooks integration models for ReAnalytics & Consulting
"""

import uuid
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.utils import timezone


class QuickBooksConnection(models.Model):
    """
    QuickBooks OAuth connection and sync management.
    Stores OAuth tokens and manages sync status.
    """

    CONNECTION_STATUS_CHOICES = [
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('revoked', 'Revoked'),
        ('error', 'Error'),
        ('pending', 'Pending Setup'),
    ]

    ENVIRONMENT_CHOICES = [
        ('production', 'Production'),
        ('sandbox', 'Sandbox'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # QuickBooks company info
    realm_id = models.CharField(
        _('realm ID'),
        max_length=100,
        unique=True,
        db_index=True,
        help_text='QuickBooks Company ID'
    )
    company_name = models.CharField(
        _('company name'),
        max_length=255,
        blank=True,
        help_text='QuickBooks company name'
    )
    company_country = models.CharField(
        _('company country'),
        max_length=2,
        blank=True
    )
    company_currency = models.CharField(
        _('company currency'),
        max_length=3,
        blank=True
    )

    # Environment
    environment = models.CharField(
        _('environment'),
        max_length=20,
        choices=ENVIRONMENT_CHOICES,
        default='production'
    )

    # OAuth tokens (should be encrypted in production)
    access_token = models.TextField(
        _('access token'),
        blank=True,
        help_text='OAuth 2.0 access token (encrypted)'
    )
    refresh_token = models.TextField(
        _('refresh token'),
        blank=True,
        help_text='OAuth 2.0 refresh token (encrypted)'
    )

    # Token expiry
    access_token_expires_at = models.DateTimeField(
        _('access token expires at'),
        null=True,
        blank=True,
        help_text='When access token expires'
    )
    refresh_token_expires_at = models.DateTimeField(
        _('refresh token expires at'),
        null=True,
        blank=True,
        help_text='When refresh token expires (typically 100 days)'
    )

    # Connection status
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=CONNECTION_STATUS_CHOICES,
        default='pending',
        db_index=True
    )
    status_message = models.TextField(
        _('status message'),
        blank=True,
        help_text='Additional status information or error message'
    )

    # Sync tracking
    last_sync_at = models.DateTimeField(
        _('last sync at'),
        null=True,
        blank=True,
        db_index=True,
        help_text='Last successful sync timestamp'
    )
    last_sync_status = models.CharField(
        _('last sync status'),
        max_length=20,
        blank=True,
        choices=[
            ('success', 'Success'),
            ('partial', 'Partial Success'),
            ('failed', 'Failed'),
        ]
    )
    last_sync_message = models.TextField(
        _('last sync message'),
        blank=True,
        help_text='Message from last sync operation'
    )
    next_sync_at = models.DateTimeField(
        _('next sync at'),
        null=True,
        blank=True,
        help_text='Scheduled next sync time'
    )

    # Sync statistics
    total_syncs = models.IntegerField(
        _('total syncs'),
        default=0,
        help_text='Total number of sync operations'
    )
    successful_syncs = models.IntegerField(
        _('successful syncs'),
        default=0
    )
    failed_syncs = models.IntegerField(
        _('failed syncs'),
        default=0
    )

    # Sync settings
    auto_sync_enabled = models.BooleanField(
        _('auto-sync enabled'),
        default=True,
        help_text='Enable automatic syncing'
    )
    sync_interval_minutes = models.IntegerField(
        _('sync interval (minutes)'),
        default=60,
        help_text='Minutes between automatic syncs'
    )

    # Entity sync flags (what to sync)
    sync_customers = models.BooleanField(
        _('sync customers'),
        default=True
    )
    sync_products = models.BooleanField(
        _('sync products'),
        default=True
    )
    sync_invoices = models.BooleanField(
        _('sync invoices'),
        default=True
    )
    sync_payments = models.BooleanField(
        _('sync payments'),
        default=True
    )
    sync_transactions = models.BooleanField(
        _('sync transactions'),
        default=True
    )

    # Sync direction
    sync_direction = models.CharField(
        _('sync direction'),
        max_length=20,
        default='bidirectional',
        choices=[
            ('to_quickbooks', 'To QuickBooks Only'),
            ('from_quickbooks', 'From QuickBooks Only'),
            ('bidirectional', 'Bidirectional'),
        ]
    )

    # Connected by
    connected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='quickbooks_connections',
        verbose_name=_('connected by')
    )
    connected_at = models.DateTimeField(
        _('connected at'),
        null=True,
        blank=True
    )

    # Disconnection
    disconnected_at = models.DateTimeField(
        _('disconnected at'),
        null=True,
        blank=True
    )
    disconnected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='disconnected_quickbooks',
        verbose_name=_('disconnected by')
    )
    disconnection_reason = models.TextField(
        _('disconnection reason'),
        blank=True
    )

    # Webhook settings
    webhook_url = models.URLField(
        _('webhook URL'),
        max_length=500,
        blank=True,
        help_text='URL for QuickBooks webhooks'
    )
    webhook_token = models.CharField(
        _('webhook token'),
        max_length=255,
        blank=True,
        help_text='Webhook verification token'
    )
    webhooks_enabled = models.BooleanField(
        _('webhooks enabled'),
        default=False
    )

    # Error tracking
    last_error_at = models.DateTimeField(
        _('last error at'),
        null=True,
        blank=True
    )
    last_error_message = models.TextField(
        _('last error message'),
        blank=True
    )
    error_count = models.IntegerField(
        _('error count'),
        default=0,
        help_text='Number of consecutive errors'
    )

    # Rate limiting
    api_calls_today = models.IntegerField(
        _('API calls today'),
        default=0,
        help_text='Number of API calls made today'
    )
    api_calls_reset_at = models.DateTimeField(
        _('API calls reset at'),
        null=True,
        blank=True,
        help_text='When API call counter resets'
    )

    # Configuration
    config = models.JSONField(
        _('configuration'),
        default=dict,
        blank=True,
        help_text='Additional QuickBooks integration settings'
    )

    # Metadata
    metadata = models.JSONField(
        _('metadata'),
        default=dict,
        blank=True,
        help_text='Additional connection metadata'
    )

    # Timestamps
    created_at = models.DateTimeField(
        _('created at'),
        auto_now_add=True
    )
    updated_at = models.DateTimeField(
        _('updated at'),
        auto_now=True
    )

    class Meta:
        db_table = 'quickbooks_connections'
        verbose_name = _('QuickBooks connection')
        verbose_name_plural = _('QuickBooks connections')
        indexes = [
            models.Index(fields=['realm_id']),
            models.Index(fields=['status']),
            models.Index(fields=['last_sync_at']),
            models.Index(fields=['next_sync_at']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"QuickBooks - {self.company_name or self.realm_id} ({self.status})"

    def is_token_expired(self):
        """Check if access token is expired"""
        if not self.access_token_expires_at:
            return True
        return timezone.now() >= self.access_token_expires_at

    def is_refresh_token_expired(self):
        """Check if refresh token is expired"""
        if not self.refresh_token_expires_at:
            return True
        return timezone.now() >= self.refresh_token_expires_at

    def needs_token_refresh(self):
        """Check if token needs refresh (within 5 minutes of expiry)"""
        if not self.access_token_expires_at:
            return True
        threshold = timezone.now() + timezone.timedelta(minutes=5)
        return threshold >= self.access_token_expires_at

    def update_tokens(self, access_token, refresh_token, expires_in=3600):
        """Update OAuth tokens"""
        self.access_token = access_token
        self.refresh_token = refresh_token
        self.access_token_expires_at = timezone.now() + timezone.timedelta(seconds=expires_in)
        self.refresh_token_expires_at = timezone.now() + timezone.timedelta(days=100)
        self.status = 'active'
        self.save()

    def mark_sync_success(self, message=''):
        """Mark sync as successful"""
        self.last_sync_at = timezone.now()
        self.last_sync_status = 'success'
        self.last_sync_message = message
        self.total_syncs += 1
        self.successful_syncs += 1
        self.error_count = 0  # Reset error count on success

        # Schedule next sync
        if self.auto_sync_enabled:
            self.next_sync_at = timezone.now() + timezone.timedelta(minutes=self.sync_interval_minutes)

        self.save()

    def mark_sync_failed(self, error_message=''):
        """Mark sync as failed"""
        self.last_sync_at = timezone.now()
        self.last_sync_status = 'failed'
        self.last_sync_message = error_message
        self.total_syncs += 1
        self.failed_syncs += 1
        self.error_count += 1
        self.last_error_at = timezone.now()
        self.last_error_message = error_message

        # Disable auto-sync after 5 consecutive errors
        if self.error_count >= 5:
            self.auto_sync_enabled = False
            self.status = 'error'

        self.save()

    def disconnect(self, user=None, reason=''):
        """Disconnect QuickBooks integration"""
        self.status = 'revoked'
        self.disconnected_at = timezone.now()
        self.disconnected_by = user
        self.disconnection_reason = reason
        self.auto_sync_enabled = False
        self.access_token = ''
        self.refresh_token = ''
        self.save()

    def increment_api_calls(self):
        """Increment API call counter"""
        now = timezone.now()

        # Reset counter if it's a new day
        if self.api_calls_reset_at is None or now >= self.api_calls_reset_at:
            self.api_calls_today = 0
            self.api_calls_reset_at = now.replace(hour=0, minute=0, second=0) + timezone.timedelta(days=1)

        self.api_calls_today += 1
        self.save(update_fields=['api_calls_today', 'api_calls_reset_at'])


class QuickBooksSyncLog(models.Model):
    """
    Detailed log of QuickBooks sync operations.
    Tracks individual sync events and their results.
    """

    SYNC_TYPE_CHOICES = [
        ('manual', 'Manual Sync'),
        ('automatic', 'Automatic Sync'),
        ('webhook', 'Webhook Triggered'),
        ('initial', 'Initial Sync'),
    ]

    STATUS_CHOICES = [
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('partial', 'Partial Success'),
    ]

    id = models.AutoField(primary_key=True)
    connection = models.ForeignKey(
        QuickBooksConnection,
        on_delete=models.CASCADE,
        related_name='sync_logs',
        verbose_name=_('connection')
    )

    # Sync details
    sync_type = models.CharField(
        _('sync type'),
        max_length=20,
        choices=SYNC_TYPE_CHOICES,
        db_index=True
    )
    status = models.CharField(
        _('status'),
        max_length=20,
        choices=STATUS_CHOICES,
        default='in_progress',
        db_index=True
    )

    # Timing
    started_at = models.DateTimeField(
        _('started at'),
        auto_now_add=True,
        db_index=True
    )
    completed_at = models.DateTimeField(
        _('completed at'),
        null=True,
        blank=True
    )
    duration_seconds = models.IntegerField(
        _('duration (seconds)'),
        null=True,
        blank=True
    )

    # Entity counts
    customers_synced = models.IntegerField(
        _('customers synced'),
        default=0
    )
    products_synced = models.IntegerField(
        _('products synced'),
        default=0
    )
    invoices_synced = models.IntegerField(
        _('invoices synced'),
        default=0
    )
    payments_synced = models.IntegerField(
        _('payments synced'),
        default=0
    )
    transactions_synced = models.IntegerField(
        _('transactions synced'),
        default=0
    )

    # Error tracking
    errors_count = models.IntegerField(
        _('errors count'),
        default=0
    )
    errors = models.JSONField(
        _('errors'),
        default=list,
        blank=True,
        help_text='List of errors encountered during sync'
    )

    # Results
    summary = models.TextField(
        _('summary'),
        blank=True,
        help_text='Human-readable sync summary'
    )
    details = models.JSONField(
        _('details'),
        default=dict,
        blank=True,
        help_text='Detailed sync results and statistics'
    )

    # Triggered by
    triggered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='quickbooks_syncs',
        verbose_name=_('triggered by')
    )

    class Meta:
        db_table = 'quickbooks_sync_logs'
        verbose_name = _('QuickBooks sync log')
        verbose_name_plural = _('QuickBooks sync logs')
        indexes = [
            models.Index(fields=['connection']),
            models.Index(fields=['sync_type']),
            models.Index(fields=['status']),
            models.Index(fields=['started_at']),
        ]
        ordering = ['-started_at']

    def __str__(self):
        return f"Sync {self.id} - {self.sync_type} - {self.status}"

    def mark_completed(self, summary=''):
        """Mark sync as completed"""
        self.completed_at = timezone.now()
        self.status = 'completed' if self.errors_count == 0 else 'partial'
        self.duration_seconds = int((self.completed_at - self.started_at).total_seconds())
        self.summary = summary
        self.save()

    def mark_failed(self, error_message=''):
        """Mark sync as failed"""
        self.completed_at = timezone.now()
        self.status = 'failed'
        self.duration_seconds = int((self.completed_at - self.started_at).total_seconds())
        self.summary = error_message
        self.save()

    def add_error(self, error_message, entity_type='', entity_id=''):
        """Add an error to the sync log"""
        error_entry = {
            'timestamp': timezone.now().isoformat(),
            'message': error_message,
            'entity_type': entity_type,
            'entity_id': entity_id
        }
        self.errors.append(error_entry)
        self.errors_count += 1
        self.save(update_fields=['errors', 'errors_count'])


class QuickBooksEntityMapping(models.Model):
    """
    Maps ReAnalytics entities to QuickBooks entities.
    Tracks bidirectional sync relationships and data integrity.
    """

    ENTITY_TYPE_CHOICES = [
        ('customer', 'Customer'),
        ('product', 'Product'),
        ('invoice', 'Invoice'),
        ('payment', 'Payment'),
        ('item', 'Item'),
    ]

    SYNC_DIRECTION_CHOICES = [
        ('to_qb', 'To QuickBooks'),
        ('from_qb', 'From QuickBooks'),
        ('bidirectional', 'Bidirectional'),
    ]

    QUICKBOOKS_TYPE_CHOICES = [
        ('Customer', 'Customer'),
        ('Item', 'Item'),
        ('Invoice', 'Invoice'),
        ('Payment', 'Payment'),
        ('SalesReceipt', 'Sales Receipt'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    connection = models.ForeignKey(
        QuickBooksConnection,
        on_delete=models.CASCADE,
        related_name='entity_mappings',
        verbose_name=_('connection')
    )

    # Entity identification
    entity_type = models.CharField(
        _('entity type'),
        max_length=50,
        choices=ENTITY_TYPE_CHOICES,
        db_index=True,
        help_text='Type of entity being mapped'
    )

    # ReAnalytics entity
    local_entity_type = models.CharField(
        _('local entity type'),
        max_length=100,
        help_text='Django model name (e.g., customers.Customer)'
    )
    local_entity_id = models.CharField(
        _('local entity ID'),
        max_length=255,
        db_index=True,
        help_text='UUID of local entity'
    )

    # QuickBooks entity
    quickbooks_id = models.CharField(
        _('QuickBooks ID'),
        max_length=255,
        db_index=True,
        help_text='QuickBooks entity ID'
    )
    quickbooks_type = models.CharField(
        _('QuickBooks type'),
        max_length=50,
        choices=QUICKBOOKS_TYPE_CHOICES,
        help_text='QuickBooks entity type'
    )
    quickbooks_sync_token = models.CharField(
        _('QuickBooks sync token'),
        max_length=255,
        blank=True,
        help_text='QuickBooks sync token for conflict detection'
    )

    # Sync tracking
    sync_direction = models.CharField(
        _('sync direction'),
        max_length=20,
        choices=SYNC_DIRECTION_CHOICES,
        default='bidirectional'
    )
    last_synced_at = models.DateTimeField(
        _('last synced at'),
        null=True,
        blank=True,
        db_index=True
    )
    last_sync_status = models.CharField(
        _('last sync status'),
        max_length=20,
        blank=True,
        choices=[
            ('success', 'Success'),
            ('failed', 'Failed'),
            ('conflict', 'Conflict Detected'),
        ]
    )
    last_sync_message = models.TextField(
        _('last sync message'),
        blank=True
    )

    # Data integrity tracking
    local_data_hash = models.CharField(
        _('local data hash'),
        max_length=64,
        blank=True,
        help_text='SHA256 hash of local entity data'
    )
    quickbooks_data_hash = models.CharField(
        _('QuickBooks data hash'),
        max_length=64,
        blank=True,
        help_text='SHA256 hash of QuickBooks entity data'
    )

    # Conflict resolution
    has_conflict = models.BooleanField(
        _('has conflict'),
        default=False,
        db_index=True,
        help_text='Indicates if data conflict exists'
    )
    conflict_detected_at = models.DateTimeField(
        _('conflict detected at'),
        null=True,
        blank=True
    )
    conflict_resolution = models.CharField(
        _('conflict resolution'),
        max_length=50,
        blank=True,
        choices=[
            ('prefer_local', 'Prefer Local'),
            ('prefer_qb', 'Prefer QuickBooks'),
            ('manual', 'Manual Resolution Required'),
        ]
    )

    # Metadata and snapshots
    metadata = models.JSONField(
        _('metadata'),
        default=dict,
        blank=True,
        help_text='Additional mapping metadata'
    )
    local_data_snapshot = models.JSONField(
        _('local data snapshot'),
        default=dict,
        blank=True,
        help_text='Last known state of local entity'
    )
    quickbooks_data_snapshot = models.JSONField(
        _('QuickBooks data snapshot'),
        default=dict,
        blank=True,
        help_text='Last known state of QuickBooks entity'
    )

    # Status
    is_active = models.BooleanField(
        _('is active'),
        default=True,
        db_index=True,
        help_text='Whether mapping is currently active'
    )

    # Timestamps
    created_at = models.DateTimeField(
        _('created at'),
        auto_now_add=True
    )
    updated_at = models.DateTimeField(
        _('updated at'),
        auto_now=True
    )

    class Meta:
        db_table = 'quickbooks_entity_mappings'
        verbose_name = _('QuickBooks entity mapping')
        verbose_name_plural = _('QuickBooks entity mappings')
        unique_together = [
            ['connection', 'local_entity_type', 'local_entity_id'],
            ['connection', 'quickbooks_id'],
        ]
        indexes = [
            models.Index(fields=['connection', 'entity_type']),
            models.Index(fields=['connection', 'local_entity_id']),
            models.Index(fields=['connection', 'quickbooks_id']),
            models.Index(fields=['entity_type', 'is_active']),
            models.Index(fields=['has_conflict']),
            models.Index(fields=['last_synced_at']),
            models.Index(fields=['connection', 'entity_type', 'is_active']),
        ]
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.entity_type}: {self.local_entity_id} <-> QB:{self.quickbooks_id}"

    def mark_sync_success(self, message=''):
        """Mark sync as successful"""
        self.last_synced_at = timezone.now()
        self.last_sync_status = 'success'
        self.last_sync_message = message
        self.has_conflict = False
        self.save()

    def mark_sync_failed(self, error_message=''):
        """Mark sync as failed"""
        self.last_synced_at = timezone.now()
        self.last_sync_status = 'failed'
        self.last_sync_message = error_message
        self.save()

    def mark_conflict(self, resolution_strategy='manual'):
        """Mark entity as having data conflict"""
        self.has_conflict = True
        self.conflict_detected_at = timezone.now()
        self.conflict_resolution = resolution_strategy
        self.last_sync_status = 'conflict'
        self.save()
