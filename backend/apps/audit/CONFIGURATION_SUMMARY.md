# Audit Logging - Configuration Summary

Quick reference for integrating the audit logging system.

## Required Changes to Existing Files

### 1. config/settings.py

```python
# Add to INSTALLED_APPS (around line 48-64)
INSTALLED_APPS = [
    # ... existing apps ...
    'apps.audit',  # ADD THIS LINE
]

# Update MIDDLEWARE (around line 66-75)
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',

    # ADD THESE THREE LINES AFTER AuthenticationMiddleware
    'apps.audit.context.RequestContextMiddleware',
    'apps.audit.middleware.AuditMiddleware',
    'apps.audit.middleware.SecurityAuditMiddleware',

    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# Add at the end of settings.py
# ============================================================================
# AUDIT LOGGING CONFIGURATION
# ============================================================================

AUDIT_ENABLED = env('AUDIT_ENABLED', default=True)
AUDIT_LOG_RETENTION_DAYS = env('AUDIT_LOG_RETENTION_DAYS', default=2555)  # 7 years
DATA_ACCESS_LOG_RETENTION_DAYS = env('DATA_ACCESS_LOG_RETENTION_DAYS', default=365)  # 1 year
AUDIT_LOG_REQUEST_BODY = env('AUDIT_LOG_REQUEST_BODY', default=False)
SECURITY_ALERT_EMAILS = env.list('SECURITY_ALERT_EMAILS', default=[])
ADMIN_EMAILS = env.list('ADMIN_EMAILS', default=[])
```

### 2. config/urls.py

```python
from django.urls import path, include

urlpatterns = [
    # ... existing patterns ...

    # ADD THIS LINE
    path('api/v1/audit/', include('apps.audit.urls')),
]
```

### 3. .env file

```bash
# Add these environment variables
AUDIT_ENABLED=true
AUDIT_LOG_RETENTION_DAYS=2555
DATA_ACCESS_LOG_RETENTION_DAYS=365
AUDIT_LOG_REQUEST_BODY=false
SECURITY_ALERT_EMAILS=security@yourcompany.com,admin@yourcompany.com
ADMIN_EMAILS=admin@yourcompany.com
```

### 4. config/celery.py (or wherever Celery Beat is configured)

```python
from celery.schedules import crontab

app.conf.beat_schedule = {
    # ... existing tasks ...

    # ADD THESE TASKS
    'analyze-suspicious-activity': {
        'task': 'apps.audit.tasks.analyze_suspicious_activity',
        'schedule': crontab(minute=0),  # Every hour
    },
    'archive-old-audit-logs': {
        'task': 'apps.audit.tasks.archive_old_audit_logs',
        'schedule': crontab(hour=2, minute=0),  # Daily at 2 AM
    },
    'cleanup-data-access-logs': {
        'task': 'apps.audit.tasks.cleanup_old_data_access_logs',
        'schedule': crontab(day_of_week=0, hour=3, minute=0),  # Sunday 3 AM
    },
    'review-unreviewed-critical': {
        'task': 'apps.audit.tasks.review_unreviewed_critical_events',
        'schedule': crontab(hour=9, minute=0),  # Daily at 9 AM
    },
}
```

## Database Migration

```bash
cd /mnt/d/scripts_path/reanalytics/backend
python manage.py makemigrations audit
python manage.py migrate audit
```

## Verification Steps

1. **Check Installation**
   ```bash
   python manage.py check
   ```

2. **Access Admin**
   - Navigate to: http://localhost:8000/admin/audit/auditlog/
   - Should see audit logs interface

3. **Test API**
   ```bash
   curl -H "Authorization: Bearer YOUR_TOKEN" \
     http://localhost:8000/api/v1/audit/logs/my-activity/
   ```

4. **Check Automatic Logging**
   - Log in to the application
   - Check admin - should see login audit log

## Files Created

```
backend/apps/audit/
├── __init__.py                 # App init
├── apps.py                     # App config
├── models.py                   # AuditLog, DataAccessLog, AuditLogArchive
├── services.py                 # AuditLogger service
├── utils.py                    # Utility functions
├── middleware.py               # Request logging
├── decorators.py               # View decorators
├── signals.py                  # Auto-logging signals
├── context.py                  # Request context
├── admin.py                    # Admin interface
├── filters.py                  # Admin filters
├── serializers.py              # API serializers
├── views.py                    # API views
├── permissions.py              # API permissions
├── urls.py                     # URL routing
├── tasks.py                    # Celery tasks
├── tests.py                    # Test suite
├── README.md                   # Full documentation
├── INTEGRATION_GUIDE.md        # Step-by-step guide
└── CONFIGURATION_SUMMARY.md    # This file
```

## Line Counts

| File | Lines | Description |
|------|-------|-------------|
| models.py | 450 | Audit log models with comprehensive fields |
| services.py | 350 | AuditLogger service and query helpers |
| utils.py | 400 | Utility functions for IP, diff, sanitize |
| middleware.py | 250 | Automatic request and security logging |
| decorators.py | 300 | View and function decorators |
| signals.py | 350 | Automatic model change logging |
| admin.py | 400 | Rich admin interface with filtering |
| views.py | 300 | REST API endpoints and analytics |
| tasks.py | 450 | Celery tasks for analysis and archival |
| serializers.py | 150 | API serialization |
| filters.py | 100 | Admin filters |
| permissions.py | 40 | API permissions |
| urls.py | 20 | URL routing |
| context.py | 60 | Request context management |
| tests.py | 200 | Comprehensive test suite |
| README.md | 800 | Full documentation |
| INTEGRATION_GUIDE.md | 250 | Installation guide |

**Total: ~4,870 lines of code**

## What Gets Logged Automatically

### Via Signals
- User login/logout/failed login
- User creation, email changes, role changes
- Transaction creation and status changes
- Commission creation, approval, payment
- Agent approval, suspension, termination
- Payout creation and completion
- Subscription changes

### Via Middleware
- All POST/PUT/PATCH/DELETE requests
- Security events (401, 403 errors)
- Failed actions
- Rate limiting violations

### Via Decorators (Manual)
- Specific view actions
- Data access events
- Bulk operations

## Quick Usage Examples

### Manual Logging
```python
from apps.audit.services import AuditLogger

AuditLogger.log(
    action='commission.approved',
    user=request.user,
    resource=commission,
    request=request
)
```

### Using Decorators
```python
from apps.audit.decorators import audit_action

@audit_action('commission.approved')
def approve_commission(request, commission_id):
    # Your code here
    pass
```

### Data Access Logging
```python
AuditLogger.log_data_access(
    user=request.user,
    resource=customer,
    access_type='export',
    fields_accessed=['ssn', 'bank_account']
)
```

## API Endpoints

- `GET /api/v1/audit/logs/` - List audit logs
- `GET /api/v1/audit/logs/{id}/` - Get log detail
- `GET /api/v1/audit/logs/my-activity/` - User's activity
- `GET /api/v1/audit/logs/resource-history/` - Resource history (admin)
- `POST /api/v1/audit/logs/{id}/review/` - Mark as reviewed (admin)
- `GET /api/v1/audit/data-access/` - List data access logs
- `GET /api/v1/audit/analytics/` - Analytics dashboard (admin)

## Admin Access

- URL: `/admin/audit/auditlog/`
- Permissions: Staff or superuser
- Features: Advanced filtering, search, export, review

## Compliance Features

- **SOX**: 7-year retention, immutable logs, financial transaction tracking
- **GDPR**: Data access logging, field-level tracking, export capabilities
- **PCI-DSS**: Security event logging, failed authentication tracking

## Performance Considerations

- All critical fields are indexed
- Automatic archival keeps main table small
- Pagination for all queries
- Fail-silent mode prevents application breakage
- Optional request body logging (disabled by default)

## Security Features

- Immutable audit logs (cannot be modified)
- Automatic sensitive data sanitization
- Access control (users see only their own logs)
- Security event detection and alerting
- Brute force attempt detection
- IP address tracking

## Support

For detailed documentation, see:
- [README.md](./README.md) - Full documentation
- [INTEGRATION_GUIDE.md](./INTEGRATION_GUIDE.md) - Step-by-step setup

For issues or questions:
- Check Django logs: `python manage.py runserver`
- Check Celery logs: `celery -A config worker -l info`
- Run tests: `python manage.py test apps.audit`
