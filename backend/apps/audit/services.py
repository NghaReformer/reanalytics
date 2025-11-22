"""
Audit logging service for creating and managing audit logs.

This service provides a centralized interface for creating audit logs
across the application, with support for automatic context extraction,
change tracking, and security event detection.
"""
from typing import Any, Dict, Optional, List
from django.conf import settings
from django.db import models
from django.contrib.auth import get_user_model

from apps.audit.models import AuditLog, DataAccessLog
from apps.audit.utils import (
    get_client_ip,
    compute_diff,
    sanitize_sensitive_data,
    extract_model_fields,
    get_request_metadata,
    is_suspicious_activity,
)

User = get_user_model()


class AuditLogger:
    """
    Service for creating audit logs with automatic context extraction.

    This service handles the creation of audit log entries with proper
    context extraction from requests, change tracking, and security
    event detection.
    """

    @staticmethod
    def log(
        action: str,
        user: Optional[User] = None,
        resource: Optional[models.Model] = None,
        old_values: Optional[Dict[str, Any]] = None,
        new_values: Optional[Dict[str, Any]] = None,
        success: bool = True,
        error_message: str = '',
        request=None,
        metadata: Optional[Dict[str, Any]] = None,
        severity: str = 'info',
        fields_to_track: Optional[List[str]] = None,
    ) -> AuditLog:
        """
        Create an audit log entry.

        Args:
            action: Action type (e.g., 'user.login', 'transaction.created')
            user: User who performed the action (None for system actions)
            resource: Django model instance that was affected
            old_values: Dictionary of values before the change
            new_values: Dictionary of values after the change
            success: Whether the action succeeded
            error_message: Error message if action failed
            request: Django HttpRequest object for context extraction
            metadata: Additional context and metadata
            severity: Severity level ('info', 'warning', 'error', 'critical')
            fields_to_track: Specific fields to track for resource changes

        Returns:
            AuditLog: Created audit log instance

        Example:
            >>> AuditLogger.log(
            ...     action='transaction.created',
            ...     user=request.user,
            ...     resource=transaction,
            ...     request=request,
            ...     metadata={'amount': 100.00}
            ... )
        """
        # Check if audit logging is enabled
        if not getattr(settings, 'AUDIT_ENABLED', True):
            return None

        # Extract request context
        ip_address = None
        user_agent = ''
        request_method = ''
        request_path = ''
        request_body = ''

        if request:
            ip_address = get_client_ip(request)
            user_agent = request.META.get('HTTP_USER_AGENT', '')[:500]
            request_method = request.method
            request_path = request.path[:500]

            # Optionally log request body (can be performance intensive)
            if getattr(settings, 'AUDIT_LOG_REQUEST_BODY', False):
                if hasattr(request, 'body'):
                    try:
                        # Sanitize request body before logging
                        import json
                        body_data = json.loads(request.body.decode('utf-8'))
                        sanitized_body = sanitize_sensitive_data(body_data)
                        request_body = json.dumps(sanitized_body)[:2000]  # Limit size
                    except (ValueError, UnicodeDecodeError):
                        request_body = ''

        # Get user email
        user_email = ''
        if user:
            user_email = getattr(user, 'email', '')

        # Get resource info
        resource_type = ''
        resource_id = ''
        resource_repr = ''

        if resource:
            resource_type = resource.__class__.__name__.lower()
            resource_id = str(resource.pk)
            resource_repr = str(resource)[:255]

            # Auto-extract field values if not provided
            if fields_to_track and not old_values and not new_values:
                new_values = extract_model_fields(resource, fields_to_track)

        # Sanitize old and new values
        if old_values:
            old_values = sanitize_sensitive_data(old_values)
        if new_values:
            new_values = sanitize_sensitive_data(new_values)

        # Compute changes
        changes = {}
        if old_values and new_values:
            changes = compute_diff(old_values, new_values)

        # Merge metadata with request metadata
        final_metadata = metadata or {}
        if request:
            final_metadata.update(get_request_metadata(request))

        # Detect suspicious activity
        if user and request:
            if is_suspicious_activity(user, action, request):
                severity = 'warning'
                final_metadata['suspicious'] = True

        # Create log entry
        try:
            audit_log = AuditLog.objects.create(
                user=user,
                user_email=user_email,
                ip_address=ip_address,
                user_agent=user_agent,
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                resource_repr=resource_repr,
                old_values=old_values or {},
                new_values=new_values or {},
                changes=changes,
                request_method=request_method,
                request_path=request_path,
                request_body=request_body,
                success=success,
                error_message=error_message[:1000],  # Limit size
                metadata=final_metadata,
                severity=severity,
            )

            # If this is a critical security event, trigger alerts
            if severity == 'critical':
                AuditLogger._trigger_security_alert(audit_log)

            return audit_log

        except Exception as e:
            # Fail silently - don't break the application if audit logging fails
            # Log to standard logging instead
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to create audit log: {str(e)}", exc_info=True)
            return None

    @staticmethod
    def log_model_change(
        action: str,
        instance: models.Model,
        old_instance: Optional[models.Model] = None,
        user: Optional[User] = None,
        request=None,
        fields_to_track: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AuditLog:
        """
        Log changes to a Django model instance.

        Automatically extracts old and new field values and computes changes.

        Args:
            action: Action type
            instance: Current model instance
            old_instance: Previous version of the instance (for updates)
            user: User who made the change
            request: Django HttpRequest object
            fields_to_track: Specific fields to track (None for all)
            metadata: Additional metadata

        Returns:
            AuditLog: Created audit log instance

        Example:
            >>> # In a view after saving a model
            >>> AuditLogger.log_model_change(
            ...     action='transaction.updated',
            ...     instance=transaction,
            ...     old_instance=old_transaction,
            ...     user=request.user,
            ...     request=request
            ... )
        """
        old_values = None
        if old_instance:
            old_values = extract_model_fields(old_instance, fields_to_track)

        new_values = extract_model_fields(instance, fields_to_track)

        return AuditLogger.log(
            action=action,
            user=user,
            resource=instance,
            old_values=old_values,
            new_values=new_values,
            request=request,
            metadata=metadata,
        )

    @staticmethod
    def log_data_access(
        user: User,
        resource: models.Model,
        access_type: str,
        fields_accessed: Optional[List[str]] = None,
        reason: str = '',
        request=None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> DataAccessLog:
        """
        Log access to sensitive data.

        Used for GDPR compliance and tracking access to PII and financial data.

        Args:
            user: User accessing the data
            resource: Resource being accessed
            access_type: Type of access ('view', 'export', 'download')
            fields_accessed: List of sensitive fields accessed
            reason: Business justification for access
            request: Django HttpRequest object
            metadata: Additional metadata

        Returns:
            DataAccessLog: Created data access log instance

        Example:
            >>> AuditLogger.log_data_access(
            ...     user=request.user,
            ...     resource=customer,
            ...     access_type='export',
            ...     fields_accessed=['ssn', 'bank_account'],
            ...     reason='Customer requested data export'
            ... )
        """
        # Extract request context
        ip_address = None
        request_path = ''

        if request:
            ip_address = get_client_ip(request)
            request_path = request.path[:500]

        # Get resource info
        resource_type = resource.__class__.__name__.lower()
        resource_id = str(resource.pk)
        resource_repr = str(resource)[:255]

        # Create data access log
        try:
            return DataAccessLog.objects.create(
                user=user,
                user_email=user.email,
                ip_address=ip_address,
                resource_type=resource_type,
                resource_id=resource_id,
                resource_repr=resource_repr,
                access_type=access_type,
                fields_accessed=fields_accessed or [],
                reason=reason[:200],
                request_path=request_path,
                metadata=metadata or {},
            )
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to create data access log: {str(e)}", exc_info=True)
            return None

    @staticmethod
    def log_security_event(
        event_type: str,
        severity: str = 'warning',
        user: Optional[User] = None,
        request=None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditLog:
        """
        Log a security event.

        Args:
            event_type: Type of security event
            severity: Severity level
            user: User involved (if any)
            request: Django HttpRequest object
            details: Event details

        Returns:
            AuditLog: Created audit log instance

        Example:
            >>> AuditLogger.log_security_event(
            ...     event_type='security.unauthorized_access',
            ...     severity='critical',
            ...     user=user,
            ...     request=request,
            ...     details={'attempted_resource': 'admin_panel'}
            ... )
        """
        return AuditLogger.log(
            action=event_type,
            user=user,
            request=request,
            metadata=details,
            severity=severity,
        )

    @staticmethod
    def log_bulk_action(
        action: str,
        user: User,
        affected_count: int,
        resource_type: str,
        request=None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AuditLog:
        """
        Log bulk actions on multiple resources.

        Args:
            action: Action type
            user: User performing the action
            affected_count: Number of resources affected
            resource_type: Type of resources
            request: Django HttpRequest object
            metadata: Additional metadata

        Returns:
            AuditLog: Created audit log instance

        Example:
            >>> AuditLogger.log_bulk_action(
            ...     action='commission.bulk_approved',
            ...     user=request.user,
            ...     affected_count=50,
            ...     resource_type='commission',
            ...     request=request
            ... )
        """
        final_metadata = metadata or {}
        final_metadata.update({
            'affected_count': affected_count,
            'bulk_action': True,
        })

        return AuditLogger.log(
            action=action,
            user=user,
            request=request,
            metadata=final_metadata,
            severity='warning' if affected_count > 100 else 'info',
        )

    @staticmethod
    def _trigger_security_alert(audit_log: AuditLog):
        """
        Trigger security alerts for critical events.

        This can send notifications to security team, create tickets, etc.

        Args:
            audit_log: The critical audit log entry
        """
        # Import here to avoid circular imports
        from apps.audit.tasks import send_security_alert

        # Queue alert task
        send_security_alert.delay(str(audit_log.id))


class AuditQueryHelper:
    """
    Helper class for querying audit logs.

    Provides convenient methods for common audit log queries.
    """

    @staticmethod
    def get_user_activity(user: User, days: int = 30):
        """
        Get recent activity for a user.

        Args:
            user: User to get activity for
            days: Number of days to look back

        Returns:
            QuerySet: Audit logs for the user
        """
        from django.utils import timezone
        from datetime import timedelta

        since = timezone.now() - timedelta(days=days)
        return AuditLog.objects.filter(
            user=user,
            timestamp__gte=since
        ).order_by('-timestamp')

    @staticmethod
    def get_resource_history(resource: models.Model):
        """
        Get audit history for a specific resource.

        Args:
            resource: Model instance to get history for

        Returns:
            QuerySet: Audit logs for the resource
        """
        resource_type = resource.__class__.__name__.lower()
        resource_id = str(resource.pk)

        return AuditLog.objects.filter(
            resource_type=resource_type,
            resource_id=resource_id
        ).order_by('-timestamp')

    @staticmethod
    def get_failed_actions(hours: int = 24):
        """
        Get failed actions in the last N hours.

        Args:
            hours: Number of hours to look back

        Returns:
            QuerySet: Failed audit logs
        """
        from django.utils import timezone
        from datetime import timedelta

        since = timezone.now() - timedelta(hours=hours)
        return AuditLog.objects.filter(
            success=False,
            timestamp__gte=since
        ).order_by('-timestamp')

    @staticmethod
    def get_security_events(severity: str = 'warning', days: int = 7):
        """
        Get security events.

        Args:
            severity: Minimum severity level
            days: Number of days to look back

        Returns:
            QuerySet: Security event audit logs
        """
        from django.utils import timezone
        from datetime import timedelta

        since = timezone.now() - timedelta(days=days)

        severity_levels = ['info', 'warning', 'error', 'critical']
        min_severity_index = severity_levels.index(severity)
        severities = severity_levels[min_severity_index:]

        return AuditLog.objects.filter(
            action__startswith='security.',
            severity__in=severities,
            timestamp__gte=since
        ).order_by('-timestamp')

    @staticmethod
    def get_unreviewed_critical_events():
        """
        Get critical events that haven't been reviewed.

        Returns:
            QuerySet: Unreviewed critical audit logs
        """
        return AuditLog.objects.filter(
            severity='critical',
            reviewed=False
        ).order_by('-timestamp')

    @staticmethod
    def get_data_access_logs(user: Optional[User] = None, days: int = 30):
        """
        Get data access logs.

        Args:
            user: Optional user to filter by
            days: Number of days to look back

        Returns:
            QuerySet: Data access logs
        """
        from django.utils import timezone
        from datetime import timedelta

        since = timezone.now() - timedelta(days=days)
        queryset = DataAccessLog.objects.filter(timestamp__gte=since)

        if user:
            queryset = queryset.filter(user=user)

        return queryset.order_by('-timestamp')
