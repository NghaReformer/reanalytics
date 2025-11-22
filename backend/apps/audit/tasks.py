"""
Celery tasks for audit logging.

Provides background tasks for audit log analysis, archival,
security alerts, and compliance reporting.
"""
from celery import shared_task
from django.utils import timezone
from django.conf import settings
from django.core.mail import send_mail
from django.db.models import Count, Q
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)


@shared_task
def analyze_suspicious_activity():
    """
    Analyze audit logs for suspicious activity patterns.

    Runs periodically to detect:
    - Multiple failed login attempts
    - Unusual access patterns
    - Rate limit violations
    - Rapid repeated actions

    Returns:
        dict: Summary of suspicious activities found
    """
    from apps.audit.models import AuditLog
    from apps.audit.services import AuditLogger

    # Look at last hour
    since = timezone.now() - timedelta(hours=1)
    suspicious_count = 0

    # 1. Check for multiple failed logins
    failed_logins = (
        AuditLog.objects.filter(
            timestamp__gte=since,
            action='user.login_failed'
        )
        .values('user_email', 'ip_address')
        .annotate(count=Count('id'))
        .filter(count__gte=5)
    )

    for entry in failed_logins:
        logger.warning(
            f"Suspicious activity: {entry['count']} failed login attempts "
            f"for {entry['user_email']} from {entry['ip_address']}"
        )

        AuditLogger.log(
            action='security.brute_force_attempt',
            user=None,
            metadata={
                'user_email': entry['user_email'],
                'ip_address': entry['ip_address'],
                'attempt_count': entry['count'],
            },
            severity='critical',
        )
        suspicious_count += 1

    # 2. Check for rate limit violations
    rate_violations = AuditLog.objects.filter(
        timestamp__gte=since,
        action='security.rate_limit_exceeded'
    ).count()

    if rate_violations > 0:
        logger.warning(f"Rate limit violations detected: {rate_violations}")
        suspicious_count += rate_violations

    # 3. Check for unusual data export activity
    exports = (
        AuditLog.objects.filter(
            timestamp__gte=since,
            action='admin.data_export'
        )
        .values('user_email')
        .annotate(count=Count('id'))
        .filter(count__gte=10)
    )

    for entry in exports:
        logger.warning(
            f"Suspicious activity: {entry['count']} data exports "
            f"by {entry['user_email']}"
        )

        AuditLogger.log(
            action='security.suspicious_activity',
            user=None,
            metadata={
                'user_email': entry['user_email'],
                'export_count': entry['count'],
                'reason': 'Unusual number of data exports',
            },
            severity='warning',
        )
        suspicious_count += 1

    # 4. Check for unauthorized access attempts
    unauthorized = AuditLog.objects.filter(
        timestamp__gte=since,
        action__in=['security.unauthorized_access', 'security.permission_denied']
    ).count()

    if unauthorized > 20:  # More than 20 unauthorized attempts in an hour
        logger.warning(f"High number of unauthorized access attempts: {unauthorized}")

    return {
        'suspicious_activities': suspicious_count,
        'failed_logins': failed_logins.count(),
        'rate_violations': rate_violations,
        'unauthorized_attempts': unauthorized,
    }


@shared_task
def archive_old_audit_logs():
    """
    Archive audit logs older than retention period.

    Moves old logs to archive table for compliance while keeping
    the main audit_logs table performant.

    Returns:
        dict: Summary of archival operation
    """
    from apps.audit.models import AuditLog, AuditLogArchive

    # Get retention period from settings (default: 7 years for financial compliance)
    retention_days = getattr(settings, 'AUDIT_LOG_RETENTION_DAYS', 2555)
    archive_date = timezone.now() - timedelta(days=retention_days)

    # Find old logs to archive
    old_logs = AuditLog.objects.filter(timestamp__lt=archive_date)
    count = old_logs.count()

    if count == 0:
        return {'archived': 0, 'message': 'No logs to archive'}

    logger.info(f"Archiving {count} audit logs older than {archive_date}")

    # Archive logs in batches
    batch_size = 1000
    archived_count = 0

    for log in old_logs.iterator(chunk_size=batch_size):
        try:
            # Create archive record
            AuditLogArchive.objects.create(
                id=log.id,
                timestamp=log.timestamp,
                user_email=log.user_email,
                ip_address=log.ip_address,
                action=log.action,
                resource_type=log.resource_type,
                resource_id=log.resource_id,
                changes=log.changes,
                metadata=log.metadata,
                severity=log.severity,
            )

            # Delete original
            log.delete()
            archived_count += 1

        except Exception as e:
            logger.error(f"Error archiving log {log.id}: {str(e)}")

    logger.info(f"Successfully archived {archived_count} audit logs")

    return {
        'archived': archived_count,
        'archive_date': archive_date.isoformat(),
    }


@shared_task
def generate_audit_report(start_date, end_date, user_email=None):
    """
    Generate audit report for date range.

    Args:
        start_date: Start date (ISO format string)
        end_date: End date (ISO format string)
        user_email: Optional user email to filter by

    Returns:
        dict: Report summary
    """
    from apps.audit.models import AuditLog
    from django.db.models import Count
    from datetime import datetime

    start = datetime.fromisoformat(start_date)
    end = datetime.fromisoformat(end_date)

    queryset = AuditLog.objects.filter(timestamp__gte=start, timestamp__lte=end)

    if user_email:
        queryset = queryset.filter(user_email=user_email)

    # Generate statistics
    total_actions = queryset.count()
    failed_actions = queryset.filter(success=False).count()
    critical_events = queryset.filter(severity='critical').count()

    actions_by_type = dict(
        queryset.values('action')
        .annotate(count=Count('id'))
        .order_by('-count')
        .values_list('action', 'count')
    )

    severity_breakdown = dict(
        queryset.values('severity')
        .annotate(count=Count('id'))
        .values_list('severity', 'count')
    )

    report = {
        'period': {
            'start': start_date,
            'end': end_date,
        },
        'user_email': user_email,
        'summary': {
            'total_actions': total_actions,
            'failed_actions': failed_actions,
            'critical_events': critical_events,
            'success_rate': round((total_actions - failed_actions) / total_actions * 100, 2) if total_actions > 0 else 0,
        },
        'actions_by_type': actions_by_type,
        'severity_breakdown': severity_breakdown,
    }

    logger.info(f"Generated audit report for {start_date} to {end_date}")

    return report


@shared_task
def send_security_alert(audit_log_id):
    """
    Send security alert for critical audit event.

    Args:
        audit_log_id: ID of the critical audit log entry

    Returns:
        bool: True if alert sent successfully
    """
    from apps.audit.models import AuditLog

    try:
        log = AuditLog.objects.get(id=audit_log_id)
    except AuditLog.DoesNotExist:
        logger.error(f"Audit log {audit_log_id} not found")
        return False

    # Prepare alert email
    subject = f"[CRITICAL SECURITY ALERT] {log.get_action_display()}"

    message = f"""
Critical security event detected in ReAnalytics platform.

Event Details:
--------------
Timestamp: {log.timestamp}
Action: {log.get_action_display()}
User: {log.user_email or 'System'}
IP Address: {log.ip_address or 'Unknown'}
Severity: {log.get_severity_display()}

Resource:
---------
Type: {log.resource_type}
ID: {log.resource_id}
Representation: {log.resource_repr}

Error Message:
--------------
{log.error_message or 'N/A'}

Metadata:
---------
{log.metadata}

This is an automated alert. Please review this event immediately.
"""

    # Get security team emails from settings
    security_emails = getattr(settings, 'SECURITY_ALERT_EMAILS', [])

    if not security_emails:
        logger.warning("No security alert emails configured")
        return False

    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=security_emails,
            fail_silently=False,
        )

        logger.info(f"Security alert sent for audit log {audit_log_id}")
        return True

    except Exception as e:
        logger.error(f"Failed to send security alert: {str(e)}")
        return False


@shared_task
def cleanup_old_data_access_logs():
    """
    Clean up old data access logs.

    Data access logs are kept for a shorter period than audit logs
    (typically 1 year for GDPR compliance).

    Returns:
        dict: Summary of cleanup operation
    """
    from apps.audit.models import DataAccessLog

    # Get retention period (default: 365 days)
    retention_days = getattr(settings, 'DATA_ACCESS_LOG_RETENTION_DAYS', 365)
    cutoff_date = timezone.now() - timedelta(days=retention_days)

    # Delete old logs
    old_logs = DataAccessLog.objects.filter(timestamp__lt=cutoff_date)
    count = old_logs.count()

    if count > 0:
        logger.info(f"Deleting {count} data access logs older than {cutoff_date}")
        old_logs.delete()

    return {
        'deleted': count,
        'cutoff_date': cutoff_date.isoformat(),
    }


@shared_task
def generate_compliance_report(start_date, end_date, report_type='gdpr'):
    """
    Generate compliance report for audit purposes.

    Args:
        start_date: Start date (ISO format string)
        end_date: End date (ISO format string)
        report_type: Type of compliance report ('gdpr', 'sox', 'general')

    Returns:
        dict: Compliance report data
    """
    from apps.audit.models import AuditLog, DataAccessLog
    from datetime import datetime

    start = datetime.fromisoformat(start_date)
    end = datetime.fromisoformat(end_date)

    if report_type == 'gdpr':
        # GDPR focuses on data access and privacy
        data_access = DataAccessLog.objects.filter(
            timestamp__gte=start,
            timestamp__lte=end
        )

        report = {
            'report_type': 'GDPR Compliance Report',
            'period': {'start': start_date, 'end': end_date},
            'data_access': {
                'total': data_access.count(),
                'by_type': dict(
                    data_access.values('access_type')
                    .annotate(count=Count('id'))
                    .values_list('access_type', 'count')
                ),
                'by_resource': dict(
                    data_access.values('resource_type')
                    .annotate(count=Count('id'))
                    .values_list('resource_type', 'count')
                ),
            },
        }

    elif report_type == 'sox':
        # SOX focuses on financial transactions and changes
        financial_actions = AuditLog.objects.filter(
            timestamp__gte=start,
            timestamp__lte=end,
            action__in=[
                'transaction.created',
                'transaction.updated',
                'commission.created',
                'commission.approved',
                'commission.paid',
                'payment.processed',
                'payout.completed',
            ]
        )

        report = {
            'report_type': 'SOX Compliance Report',
            'period': {'start': start_date, 'end': end_date},
            'financial_transactions': {
                'total': financial_actions.count(),
                'by_action': dict(
                    financial_actions.values('action')
                    .annotate(count=Count('id'))
                    .values_list('action', 'count')
                ),
                'failed': financial_actions.filter(success=False).count(),
            },
        }

    else:
        # General compliance report
        all_logs = AuditLog.objects.filter(
            timestamp__gte=start,
            timestamp__lte=end
        )

        report = {
            'report_type': 'General Audit Report',
            'period': {'start': start_date, 'end': end_date},
            'summary': {
                'total_actions': all_logs.count(),
                'failed_actions': all_logs.filter(success=False).count(),
                'critical_events': all_logs.filter(severity='critical').count(),
                'security_events': all_logs.filter(action__startswith='security.').count(),
            },
        }

    logger.info(f"Generated {report_type} compliance report for {start_date} to {end_date}")

    return report


@shared_task
def review_unreviewed_critical_events():
    """
    Alert admins about unreviewed critical events.

    Runs daily to ensure critical events are reviewed promptly.

    Returns:
        dict: Summary of unreviewed events
    """
    from apps.audit.models import AuditLog

    # Find unreviewed critical events older than 24 hours
    cutoff = timezone.now() - timedelta(hours=24)
    unreviewed = AuditLog.objects.filter(
        severity='critical',
        reviewed=False,
        timestamp__lt=cutoff
    )

    count = unreviewed.count()

    if count > 0:
        logger.warning(f"Found {count} unreviewed critical events older than 24 hours")

        # Send alert email
        subject = f"[AUDIT ALERT] {count} Unreviewed Critical Events"
        message = f"""
There are {count} critical audit events that have not been reviewed for over 24 hours.

Please review these events immediately in the admin panel:
- Navigate to Audit Logs
- Filter by Severity: Critical and Reviewed: No

This is an automated reminder to ensure compliance with security policies.
"""

        admin_emails = getattr(settings, 'ADMIN_EMAILS', [])

        if admin_emails:
            try:
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=admin_emails,
                    fail_silently=False,
                )
                logger.info("Sent alert for unreviewed critical events")
            except Exception as e:
                logger.error(f"Failed to send alert: {str(e)}")

    return {
        'unreviewed_count': count,
        'alert_sent': count > 0,
    }
