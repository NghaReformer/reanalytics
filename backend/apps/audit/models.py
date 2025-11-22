"""
Audit logging models for tracking sensitive operations.

These models provide comprehensive audit trail for:
- Compliance: SOX, GDPR, financial regulations
- Security: Detect suspicious activities, unauthorized access
- Debugging: Track changes to critical data
- Forensics: Investigate issues after the fact
"""
import uuid
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _


class AuditLog(models.Model):
    """
    Comprehensive audit log for tracking sensitive operations.

    This model provides an immutable record of all critical actions
    performed in the system, including user actions, data changes,
    security events, and administrative operations.
    """

    # Core identification
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text="Unique identifier for this audit log entry"
    )
    timestamp = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        help_text="When this action occurred"
    )

    # User tracking
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
        help_text="User who performed this action (null for system actions)"
    )
    user_email = models.EmailField(
        blank=True,
        help_text="Denormalized email for retention after user deletion"
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        db_index=True,
        help_text="IP address of the client making the request"
    )
    user_agent = models.TextField(
        blank=True,
        help_text="Browser/client user agent string"
    )

    # Action tracking
    ACTION_CHOICES = [
        # User actions
        ('user.login', _('User Login')),
        ('user.logout', _('User Logout')),
        ('user.login_failed', _('Login Failed')),
        ('user.password_changed', _('Password Changed')),
        ('user.password_reset_requested', _('Password Reset Requested')),
        ('user.password_reset_completed', _('Password Reset Completed')),
        ('user.email_changed', _('Email Changed')),
        ('user.email_verified', _('Email Verified')),
        ('user.created', _('User Created')),
        ('user.updated', _('User Updated')),
        ('user.deleted', _('User Deleted')),
        ('user.role_changed', _('User Role Changed')),
        ('user.permissions_changed', _('User Permissions Changed')),
        ('user.profile_updated', _('Profile Updated')),
        ('user.2fa_enabled', _('2FA Enabled')),
        ('user.2fa_disabled', _('2FA Disabled')),

        # Agent actions
        ('agent.created', _('Agent Created')),
        ('agent.updated', _('Agent Updated')),
        ('agent.approved', _('Agent Approved')),
        ('agent.rejected', _('Agent Rejected')),
        ('agent.suspended', _('Agent Suspended')),
        ('agent.reactivated', _('Agent Reactivated')),
        ('agent.terminated', _('Agent Terminated')),
        ('agent.payment_info_changed', _('Payment Info Changed')),
        ('agent.tier_changed', _('Tier Changed')),
        ('agent.contract_signed', _('Contract Signed')),
        ('agent.documents_uploaded', _('Documents Uploaded')),

        # Customer actions
        ('customer.created', _('Customer Created')),
        ('customer.updated', _('Customer Updated')),
        ('customer.deleted', _('Customer Deleted')),
        ('customer.upgraded_to_agent', _('Upgraded to Agent')),
        ('customer.merged', _('Customer Merged')),

        # Transaction actions
        ('transaction.created', _('Transaction Created')),
        ('transaction.updated', _('Transaction Updated')),
        ('transaction.completed', _('Transaction Completed')),
        ('transaction.refunded', _('Transaction Refunded')),
        ('transaction.partially_refunded', _('Partially Refunded')),
        ('transaction.failed', _('Transaction Failed')),
        ('transaction.cancelled', _('Transaction Cancelled')),
        ('transaction.voided', _('Transaction Voided')),

        # Commission actions
        ('commission.created', _('Commission Created')),
        ('commission.calculated', _('Commission Calculated')),
        ('commission.approved', _('Commission Approved')),
        ('commission.rejected', _('Commission Rejected')),
        ('commission.paid', _('Commission Paid')),
        ('commission.adjusted', _('Commission Adjusted')),
        ('commission.disputed', _('Commission Disputed')),
        ('commission.reversed', _('Commission Reversed')),

        # Payment actions
        ('payment.initiated', _('Payment Initiated')),
        ('payment.processed', _('Payment Processed')),
        ('payment.completed', _('Payment Completed')),
        ('payment.failed', _('Payment Failed')),
        ('payment.refunded', _('Payment Refunded')),
        ('payment.chargeback', _('Chargeback')),
        ('payout.created', _('Payout Created')),
        ('payout.approved', _('Payout Approved')),
        ('payout.processed', _('Payout Processed')),
        ('payout.completed', _('Payout Completed')),
        ('payout.failed', _('Payout Failed')),
        ('payout.cancelled', _('Payout Cancelled')),

        # Subscription actions
        ('subscription.created', _('Subscription Created')),
        ('subscription.updated', _('Subscription Updated')),
        ('subscription.activated', _('Subscription Activated')),
        ('subscription.renewed', _('Subscription Renewed')),
        ('subscription.cancelled', _('Subscription Cancelled')),
        ('subscription.suspended', _('Subscription Suspended')),
        ('subscription.resumed', _('Subscription Resumed')),
        ('subscription.expired', _('Subscription Expired')),
        ('subscription.plan_changed', _('Plan Changed')),

        # Admin actions
        ('admin.settings_changed', _('Settings Changed')),
        ('admin.config_updated', _('Configuration Updated')),
        ('admin.bulk_action', _('Bulk Action Performed')),
        ('admin.data_export', _('Data Exported')),
        ('admin.data_import', _('Data Imported')),
        ('admin.cache_cleared', _('Cache Cleared')),
        ('admin.database_backup', _('Database Backup')),
        ('admin.user_impersonated', _('User Impersonated')),

        # Security events
        ('security.suspicious_activity', _('Suspicious Activity')),
        ('security.rate_limit_exceeded', _('Rate Limit Exceeded')),
        ('security.unauthorized_access', _('Unauthorized Access')),
        ('security.permission_denied', _('Permission Denied')),
        ('security.invalid_token', _('Invalid Token')),
        ('security.session_expired', _('Session Expired')),
        ('security.brute_force_attempt', _('Brute Force Attempt')),
        ('security.data_breach_attempt', _('Data Breach Attempt')),

        # System events
        ('system.error', _('System Error')),
        ('system.warning', _('System Warning')),
        ('system.maintenance_started', _('Maintenance Started')),
        ('system.maintenance_completed', _('Maintenance Completed')),
    ]

    action = models.CharField(
        max_length=50,
        db_index=True,
        choices=ACTION_CHOICES,
        help_text="Type of action performed"
    )

    # Resource tracking (polymorphic)
    resource_type = models.CharField(
        max_length=100,
        db_index=True,
        blank=True,
        help_text="Type of resource affected (e.g., 'transaction', 'commission')"
    )
    resource_id = models.CharField(
        max_length=255,
        db_index=True,
        blank=True,
        help_text="ID of the affected resource (UUID as string)"
    )
    resource_repr = models.CharField(
        max_length=255,
        blank=True,
        help_text="Human-readable representation of the resource"
    )

    # Change tracking
    old_values = models.JSONField(
        default=dict,
        blank=True,
        help_text="State before the change"
    )
    new_values = models.JSONField(
        default=dict,
        blank=True,
        help_text="State after the change"
    )
    changes = models.JSONField(
        default=dict,
        blank=True,
        help_text="Computed diff of what changed"
    )

    # Request context
    request_method = models.CharField(
        max_length=10,
        blank=True,
        help_text="HTTP method (GET, POST, PUT, DELETE, etc.)"
    )
    request_path = models.CharField(
        max_length=500,
        blank=True,
        help_text="URL path of the request"
    )
    request_body = models.TextField(
        blank=True,
        help_text="Request body (if enabled in settings)"
    )

    # Status and metadata
    success = models.BooleanField(
        default=True,
        db_index=True,
        help_text="Whether the action succeeded"
    )
    error_message = models.TextField(
        blank=True,
        help_text="Error message if action failed"
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional context and metadata"
    )

    # Severity for security events
    SEVERITY_CHOICES = [
        ('info', _('Info')),
        ('warning', _('Warning')),
        ('error', _('Error')),
        ('critical', _('Critical')),
    ]

    severity = models.CharField(
        max_length=20,
        choices=SEVERITY_CHOICES,
        default='info',
        db_index=True,
        help_text="Severity level of this event"
    )

    # Review and investigation tracking
    reviewed = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Whether this log has been reviewed by an admin"
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_audit_logs',
        help_text="Admin who reviewed this log"
    )
    reviewed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When this log was reviewed"
    )
    review_notes = models.TextField(
        blank=True,
        help_text="Notes from log review"
    )

    class Meta:
        db_table = 'audit_logs'
        ordering = ['-timestamp']
        verbose_name = _('Audit Log')
        verbose_name_plural = _('Audit Logs')
        indexes = [
            models.Index(fields=['timestamp'], name='audit_timestamp_idx'),
            models.Index(fields=['user', 'timestamp'], name='audit_user_time_idx'),
            models.Index(fields=['action', 'timestamp'], name='audit_action_time_idx'),
            models.Index(fields=['resource_type', 'resource_id'], name='audit_resource_idx'),
            models.Index(fields=['success'], name='audit_success_idx'),
            models.Index(fields=['severity'], name='audit_severity_idx'),
            models.Index(fields=['ip_address'], name='audit_ip_idx'),
            models.Index(fields=['reviewed'], name='audit_reviewed_idx'),
        ]
        permissions = [
            ('view_all_audit_logs', 'Can view all audit logs'),
            ('export_audit_logs', 'Can export audit logs'),
            ('review_audit_logs', 'Can review and annotate audit logs'),
        ]

    def __str__(self):
        """String representation of audit log."""
        user_str = self.user_email or str(self.user) if self.user else 'System'
        return f"{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')} - {user_str} - {self.get_action_display()}"

    def save(self, *args, **kwargs):
        """
        Override save to enforce immutability after creation.
        Audit logs should never be modified, only created.
        """
        if self.pk is not None:
            raise ValueError("Audit logs are immutable and cannot be modified after creation")

        # Denormalize user email for retention
        if self.user and not self.user_email:
            self.user_email = self.user.email

        super().save(*args, **kwargs)

    def get_change_summary(self):
        """Get a human-readable summary of changes."""
        if not self.changes:
            return "No changes recorded"

        summary = []
        for field, change in self.changes.items():
            if isinstance(change, dict) and 'old' in change and 'new' in change:
                summary.append(f"{field}: {change['old']} → {change['new']}")
            else:
                summary.append(f"{field}: {change}")

        return ", ".join(summary)


class DataAccessLog(models.Model):
    """
    Track access to sensitive data (PII, financial data).

    This model provides a specialized audit trail for data access
    events, particularly useful for GDPR compliance and detecting
    unauthorized access to sensitive information.
    """

    # Core identification
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    timestamp = models.DateTimeField(
        auto_now_add=True,
        db_index=True
    )

    # User tracking
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='data_access_logs',
        help_text="User who accessed the data"
    )
    user_email = models.EmailField(
        blank=True,
        help_text="Denormalized email for retention"
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        db_index=True
    )

    # Resource tracking
    resource_type = models.CharField(
        max_length=100,
        db_index=True,
        help_text="Type of resource accessed"
    )
    resource_id = models.CharField(
        max_length=255,
        db_index=True,
        help_text="ID of the accessed resource"
    )
    resource_repr = models.CharField(
        max_length=255,
        blank=True,
        help_text="Human-readable representation"
    )

    # Access details
    ACCESS_TYPE_CHOICES = [
        ('view', _('View')),
        ('export', _('Export')),
        ('download', _('Download')),
        ('print', _('Print')),
        ('search', _('Search')),
    ]

    access_type = models.CharField(
        max_length=20,
        choices=ACCESS_TYPE_CHOICES,
        db_index=True,
        help_text="Type of data access"
    )

    fields_accessed = models.JSONField(
        default=list,
        blank=True,
        help_text="List of sensitive fields that were accessed"
    )

    # Business justification
    reason = models.CharField(
        max_length=200,
        blank=True,
        help_text="Business justification for accessing this data"
    )

    # Request context
    request_path = models.CharField(
        max_length=500,
        blank=True
    )

    # Metadata
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional context"
    )

    class Meta:
        db_table = 'data_access_logs'
        ordering = ['-timestamp']
        verbose_name = _('Data Access Log')
        verbose_name_plural = _('Data Access Logs')
        indexes = [
            models.Index(fields=['timestamp'], name='data_access_time_idx'),
            models.Index(fields=['user', 'timestamp'], name='data_access_user_idx'),
            models.Index(fields=['resource_type', 'resource_id'], name='data_access_resource_idx'),
            models.Index(fields=['access_type'], name='data_access_type_idx'),
            models.Index(fields=['ip_address'], name='data_access_ip_idx'),
        ]

    def __str__(self):
        """String representation of data access log."""
        user_str = self.user_email or str(self.user) if self.user else 'Unknown'
        return f"{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')} - {user_str} - {self.access_type} {self.resource_type}"

    def save(self, *args, **kwargs):
        """Override save to enforce immutability and denormalize data."""
        if self.pk is not None:
            raise ValueError("Data access logs are immutable and cannot be modified after creation")

        # Denormalize user email
        if self.user and not self.user_email:
            self.user_email = self.user.email

        super().save(*args, **kwargs)


class AuditLogArchive(models.Model):
    """
    Archive table for old audit logs.

    Logs are moved here after retention period for compliance
    while keeping the main audit_logs table performant.
    """

    # Same fields as AuditLog but with read-only access
    id = models.UUIDField(primary_key=True)
    timestamp = models.DateTimeField(db_index=True)
    user_email = models.EmailField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    action = models.CharField(max_length=50, db_index=True)
    resource_type = models.CharField(max_length=100, blank=True)
    resource_id = models.CharField(max_length=255, blank=True)
    changes = models.JSONField(default=dict, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    severity = models.CharField(max_length=20, default='info')

    # Archive metadata
    archived_at = models.DateTimeField(auto_now_add=True)
    archived_by = models.CharField(max_length=100, default='system')

    class Meta:
        db_table = 'audit_logs_archive'
        ordering = ['-timestamp']
        verbose_name = _('Archived Audit Log')
        verbose_name_plural = _('Archived Audit Logs')
        indexes = [
            models.Index(fields=['timestamp'], name='archive_timestamp_idx'),
            models.Index(fields=['action'], name='archive_action_idx'),
        ]

    def __str__(self):
        return f"Archived: {self.timestamp} - {self.action}"
