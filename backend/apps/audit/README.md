# Audit Logging System

Comprehensive audit logging system for the ReAnalytics & Consulting platform to track sensitive operations for compliance, security, and debugging.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Installation](#installation)
- [Usage](#usage)
- [API Endpoints](#api-endpoints)
- [Admin Interface](#admin-interface)
- [Compliance](#compliance)
- [Performance](#performance)
- [Security](#security)

## Overview

The audit logging system provides a complete audit trail of all sensitive operations in the platform, including:

- User authentication and authorization
- Financial transactions
- Commission calculations and payments
- Agent management
- Data access to PII and financial information
- Administrative actions
- Security events

## Features

### Core Features

1. **Comprehensive Logging**
   - Automatic logging via signals and middleware
   - Manual logging via service and decorators
   - Before/after state tracking
   - Change computation and diff tracking

2. **Security Monitoring**
   - Failed login detection
   - Brute force attempt detection
   - Rate limiting violations
   - Unauthorized access attempts
   - Suspicious activity patterns

3. **Data Access Tracking (GDPR Compliance)**
   - Track access to sensitive data
   - Record which fields were accessed
   - Business justification tracking
   - Export and download tracking

4. **Compliance**
   - SOX: 7-year retention for financial records
   - GDPR: Data access logging and export
   - Audit trail immutability
   - Compliance report generation

5. **Analytics Dashboard**
   - Activity statistics
   - Top users and actions
   - Security event summaries
   - Failure analysis

6. **Admin Interface**
   - Advanced filtering and search
   - Visual change diffs
   - Review and annotation
   - Export capabilities (JSON, CSV)

## Installation

See [INTEGRATION_GUIDE.md](./INTEGRATION_GUIDE.md) for detailed installation instructions.

Quick start:

```bash
# 1. Add 'apps.audit' to INSTALLED_APPS
# 2. Add audit middleware to MIDDLEWARE
# 3. Run migrations
python manage.py makemigrations audit
python manage.py migrate audit

# 4. Configure environment variables
# 5. Set up Celery beat tasks
```

## Usage

### Automatic Logging

Most operations are logged automatically through signals and middleware:

```python
# User login - automatically logged
user = authenticate(username='user@example.com', password='password')

# Transaction creation - automatically logged via signal
transaction = Transaction.objects.create(
    customer=customer,
    product=product,
    amount=100.00
)

# Commission approval - automatically logged via signal
commission.status = 'approved'
commission.save()
```

### Manual Logging

Use the `AuditLogger` service for manual logging:

```python
from apps.audit.services import AuditLogger

# Simple action logging
AuditLogger.log(
    action='commission.calculated',
    user=request.user,
    metadata={'amount': commission.amount}
)

# Logging with resource
AuditLogger.log(
    action='transaction.refunded',
    user=request.user,
    resource=transaction,
    metadata={'refund_amount': 50.00}
)

# Logging with change tracking
AuditLogger.log_model_change(
    action='agent.tier_changed',
    instance=agent,
    old_instance=old_agent,
    user=request.user,
    request=request
)
```

### Using Decorators

Decorate views and functions for automatic logging:

```python
from apps.audit.decorators import audit_action, audit_data_access

# Audit a view action
@audit_action('commission.approved', severity='warning')
def approve_commission(request, commission_id):
    commission = Commission.objects.get(id=commission_id)
    commission.approve()
    return JsonResponse({'status': 'approved'})

# Track data access
@audit_data_access(
    access_type='export',
    resource_getter=lambda request, pk: Customer.objects.get(id=pk),
    fields_accessed=['ssn', 'bank_account'],
    reason='Customer data export request'
)
def export_customer_data(request, pk):
    customer = Customer.objects.get(id=pk)
    # Export logic...
    return response

# For class-based views
class CommissionViewSet(viewsets.ModelViewSet):
    @audit_method('commission.approved')
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        commission = self.get_object()
        commission.approve()
        return Response({'status': 'approved'})
```

### Logging Data Access (GDPR)

Track access to sensitive data:

```python
from apps.audit.services import AuditLogger

AuditLogger.log_data_access(
    user=request.user,
    resource=customer,
    access_type='view',
    fields_accessed=['ssn', 'tax_id', 'bank_account'],
    reason='Customer support verification',
    request=request
)
```

### Logging Security Events

Log security-related events:

```python
from apps.audit.services import AuditLogger

AuditLogger.log_security_event(
    event_type='security.unauthorized_access',
    severity='critical',
    user=user,
    request=request,
    details={
        'attempted_resource': 'admin_panel',
        'permission_required': 'admin'
    }
)
```

### Logging Bulk Actions

Track bulk operations:

```python
from apps.audit.services import AuditLogger

affected_count = Commission.objects.filter(status='pending').update(status='approved')

AuditLogger.log_bulk_action(
    action='commission.bulk_approved',
    user=request.user,
    affected_count=affected_count,
    resource_type='commission',
    request=request
)
```

## API Endpoints

### Audit Logs

```
GET /api/v1/audit/logs/
- List audit logs (paginated)
- Query params: action, severity, success, resource_type, start_date, end_date
- Regular users see only their own logs
- Admins see all logs

GET /api/v1/audit/logs/{id}/
- Get audit log detail

GET /api/v1/audit/logs/my-activity/
- Get current user's activity
- Query params: days (default: 30)

GET /api/v1/audit/logs/resource-history/?resource_type=transaction&resource_id=123
- Get audit history for a specific resource
- Admin only

POST /api/v1/audit/logs/{id}/review/
- Mark audit log as reviewed
- Admin only
- Body: {"review_notes": "Reviewed and approved"}

GET /api/v1/audit/logs/failed-actions/
- Get recent failed actions
- Query params: hours (default: 24)
- Admin only

GET /api/v1/audit/logs/security-events/
- Get security events
- Query params: severity (default: warning), days (default: 7)
- Admin only

GET /api/v1/audit/logs/unreviewed-critical/
- Get unreviewed critical events
- Admin only
```

### Data Access Logs

```
GET /api/v1/audit/data-access/
- List data access logs
- Query params: access_type, resource_type, start_date, end_date

GET /api/v1/audit/data-access/{id}/
- Get data access log detail

GET /api/v1/audit/data-access/my-access/
- Get current user's data access logs
- Query params: days (default: 30)
```

### Analytics

```
GET /api/v1/audit/analytics/
- Get audit analytics dashboard
- Query params: days (default: 30)
- Admin only
- Returns:
  - total_logs
  - failed_actions
  - security_events
  - critical_events
  - unreviewed_critical
  - top_users
  - top_actions
  - actions_by_day
  - severity_breakdown
```

### Example API Usage

```bash
# Get my activity
curl -H "Authorization: Bearer YOUR_TOKEN" \
  "http://localhost:8000/api/v1/audit/logs/my-activity/?days=7"

# Get audit logs with filters
curl -H "Authorization: Bearer ADMIN_TOKEN" \
  "http://localhost:8000/api/v1/audit/logs/?severity=critical&success=false"

# Get resource history
curl -H "Authorization: Bearer ADMIN_TOKEN" \
  "http://localhost:8000/api/v1/audit/logs/resource-history/?resource_type=transaction&resource_id=abc-123"

# Get analytics
curl -H "Authorization: Bearer ADMIN_TOKEN" \
  "http://localhost:8000/api/v1/audit/analytics/?days=30"
```

## Admin Interface

Access the admin interface at `/admin/audit/auditlog/`

### Features

- **Advanced Filtering**
  - By action category (user, transaction, commission, etc.)
  - By severity (info, warning, error, critical)
  - By success/failure
  - By review status
  - By date range (today, week, month, etc.)

- **Search**
  - User email
  - IP address
  - Resource ID
  - Action type

- **Visual Displays**
  - Color-coded severity
  - Success/failure icons
  - Change diffs in table format
  - JSON formatting for metadata

- **Actions**
  - Mark as reviewed
  - Export as JSON
  - Export as CSV

- **Read-Only**
  - All audit logs are immutable
  - No add, edit, or delete permissions
  - Preserves audit trail integrity

## Compliance

### SOX (Sarbanes-Oxley) Compliance

- **7-year retention** for financial transaction logs
- **Immutable audit trail** - logs cannot be modified or deleted
- **Comprehensive tracking** of all financial transactions
- **Change tracking** for commission calculations and payments
- **User accountability** - all actions tracked to specific users

Relevant actions:
- `transaction.*`
- `commission.*`
- `payment.*`
- `payout.*`

### GDPR Compliance

- **Data access logging** - track who accessed what data
- **Field-level tracking** - record which sensitive fields were accessed
- **Business justification** - require reason for data access
- **Data export tracking** - log all data exports
- **Right to audit** - users can view their own activity

Use `DataAccessLog` model and `log_data_access()` for GDPR compliance.

### PCI-DSS Compliance

- **Security event logging** - track all security events
- **Failed authentication tracking** - log failed logins
- **Unauthorized access logging** - track 401/403 errors
- **Critical event alerts** - immediate notification for security events

### Retention Policies

Configure in settings:

```python
# SOX: 7 years for financial records
AUDIT_LOG_RETENTION_DAYS = 2555  # 7 years

# GDPR: 1 year for data access logs
DATA_ACCESS_LOG_RETENTION_DAYS = 365  # 1 year
```

Logs are automatically archived (not deleted) by Celery task:
```python
apps.audit.tasks.archive_old_audit_logs
```

## Performance

### Database Optimization

- **Indexes** on frequently queried fields:
  - timestamp
  - user + timestamp
  - action + timestamp
  - resource_type + resource_id
  - success, severity, reviewed, ip_address

- **Automatic archival** moves old logs to archive table
- **Pagination** for all list endpoints
- **Select related** optimization in querysets

### Performance Impact

- **Minimal overhead** - async logging where possible
- **Fail silently** - audit failures don't break application
- **Configurable** - can disable request body logging
- **Optimized signals** - only track necessary fields

### Monitoring Performance

```python
# Check audit log count
from apps.audit.models import AuditLog
AuditLog.objects.count()

# Check average log size
AuditLog.objects.aggregate(Avg('metadata'))

# Find slow queries
# Enable Django Debug Toolbar or use django-silk
```

### Performance Tips

1. **Archive regularly** - Run archive task to keep main table small
2. **Disable request body logging** - Set `AUDIT_LOG_REQUEST_BODY=false`
3. **Use indexes** - All critical fields are indexed
4. **Filter queries** - Always use date ranges when querying
5. **Paginate results** - Never load all logs at once

## Security

### Immutability

Audit logs are **immutable** - they cannot be modified or deleted after creation:

```python
# This will raise ValueError
log = AuditLog.objects.get(id=log_id)
log.action = 'different.action'
log.save()  # Raises ValueError
```

### Sensitive Data Protection

Sensitive data is automatically sanitized before logging:

```python
# These fields are automatically redacted:
- password
- token
- api_key
- secret
- ssn
- credit_card
- cvv
```

### Access Control

- **Authentication required** for all API endpoints
- **Regular users** can only see their own activity
- **Admins** can see all logs and analytics
- **Review permission** - separate permission for reviewing logs

### Security Monitoring

Automatic detection of:
- **Brute force attacks** - 5+ failed logins
- **Rate limiting violations** - Rapid repeated actions
- **Unusual patterns** - IP changes, bulk operations
- **Unauthorized access** - 401/403 errors

Security events trigger:
- Critical severity audit logs
- Email alerts to security team
- Real-time notifications (if configured)

### Security Best Practices

1. **Enable all middleware** - Both audit and security middleware
2. **Configure alerts** - Set `SECURITY_ALERT_EMAILS`
3. **Review critical events** - Check unreviewed critical logs daily
4. **Run analysis tasks** - Enable `analyze_suspicious_activity` task
5. **Monitor failed actions** - Regularly check failed action logs
6. **Protect admin access** - Restrict audit admin to superusers only

## Celery Tasks

### Scheduled Tasks

```python
# Analyze suspicious activity (hourly)
apps.audit.tasks.analyze_suspicious_activity()

# Archive old audit logs (daily)
apps.audit.tasks.archive_old_audit_logs()

# Clean up data access logs (weekly)
apps.audit.tasks.cleanup_old_data_access_logs()

# Review unreviewed critical events (daily)
apps.audit.tasks.review_unreviewed_critical_events()
```

### On-Demand Tasks

```python
# Generate audit report
from apps.audit.tasks import generate_audit_report
report = generate_audit_report.delay(
    start_date='2024-01-01',
    end_date='2024-12-31',
    user_email='user@example.com'  # Optional
)

# Generate compliance report
from apps.audit.tasks import generate_compliance_report
report = generate_compliance_report.delay(
    start_date='2024-01-01',
    end_date='2024-12-31',
    report_type='sox'  # or 'gdpr' or 'general'
)
```

## Testing

Run the test suite:

```bash
python manage.py test apps.audit
```

Run specific tests:

```bash
# Test models
python manage.py test apps.audit.tests.AuditLogModelTests

# Test logger service
python manage.py test apps.audit.tests.AuditLoggerTests

# Test utilities
python manage.py test apps.audit.tests.UtilityFunctionTests
```

## Troubleshooting

### Logs Not Being Created

1. Check `AUDIT_ENABLED=true` in settings
2. Verify middleware is installed
3. Check signals are connected (run `python manage.py check`)
4. Look for errors in application logs

### Performance Issues

1. Check audit log table size: `AuditLog.objects.count()`
2. Run archive task: `python manage.py audit_archive`
3. Disable request body logging: `AUDIT_LOG_REQUEST_BODY=false`
4. Add database indexes if needed

### Email Alerts Not Sending

1. Verify `SECURITY_ALERT_EMAILS` configured
2. Check `DEFAULT_FROM_EMAIL` is set
3. Verify email backend configured
4. Check Celery worker is running

## File Structure

```
apps/audit/
├── __init__.py
├── apps.py                 # App configuration
├── models.py               # AuditLog, DataAccessLog, AuditLogArchive
├── services.py             # AuditLogger service, query helpers
├── utils.py                # Utility functions (IP, diff, sanitize)
├── middleware.py           # Request logging middleware
├── decorators.py           # View decorators for logging
├── signals.py              # Automatic logging via signals
├── context.py              # Request context management
├── admin.py                # Django admin interface
├── filters.py              # Admin filters
├── serializers.py          # DRF serializers
├── views.py                # API viewsets
├── permissions.py          # API permissions
├── urls.py                 # URL routing
├── tasks.py                # Celery tasks
├── tests.py                # Test suite
├── README.md               # This file
└── INTEGRATION_GUIDE.md    # Installation guide
```

## Contributing

When adding new auditable actions:

1. Add action to `ACTION_CHOICES` in `models.py`
2. Add signal handler in `signals.py` if automatic
3. Update documentation
4. Add tests

## License

Proprietary - ReAnalytics & Consulting Platform
