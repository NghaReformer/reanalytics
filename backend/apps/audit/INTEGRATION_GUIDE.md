# Audit Logging Integration Guide

This guide explains how to integrate the audit logging system into your Django project.

## Step 1: Update Settings

Add the following to `/mnt/d/scripts_path/reanalytics/backend/config/settings.py`:

### Add to INSTALLED_APPS

```python
INSTALLED_APPS = [
    # ... existing apps ...
    'apps.audit',  # Add this line
]
```

### Add to MIDDLEWARE

```python
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',

    # Add audit middleware AFTER authentication middleware
    'apps.audit.context.RequestContextMiddleware',  # Required for signals
    'apps.audit.middleware.AuditMiddleware',  # General audit logging
    'apps.audit.middleware.SecurityAuditMiddleware',  # Security event logging

    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
```

### Add Audit Configuration

Add these settings at the end of your settings.py:

```python
# ============================================================================
# AUDIT LOGGING CONFIGURATION
# ============================================================================

# Enable/disable audit logging globally
AUDIT_ENABLED = env('AUDIT_ENABLED', default=True)

# Retention period for audit logs (default: 7 years for SOX compliance)
AUDIT_LOG_RETENTION_DAYS = env('AUDIT_LOG_RETENTION_DAYS', default=2555)

# Retention period for data access logs (default: 1 year for GDPR)
DATA_ACCESS_LOG_RETENTION_DAYS = env('DATA_ACCESS_LOG_RETENTION_DAYS', default=365)

# Whether to log request body (can impact performance)
AUDIT_LOG_REQUEST_BODY = env('AUDIT_LOG_REQUEST_BODY', default=False)

# Email addresses for security alerts
SECURITY_ALERT_EMAILS = env.list('SECURITY_ALERT_EMAILS', default=[])

# Email addresses for admin alerts
ADMIN_EMAILS = env.list('ADMIN_EMAILS', default=[])
```

## Step 2: Update URL Configuration

Add audit URLs to `/mnt/d/scripts_path/reanalytics/backend/config/urls.py`:

```python
from django.urls import path, include

urlpatterns = [
    # ... existing patterns ...
    path('api/v1/audit/', include('apps.audit.urls')),
]
```

## Step 3: Run Migrations

Create and run migrations for the audit app:

```bash
cd /mnt/d/scripts_path/reanalytics/backend
python manage.py makemigrations audit
python manage.py migrate audit
```

## Step 4: Configure Celery Beat Tasks

Add periodic tasks to your Celery beat schedule in `config/celery.py` or wherever you configure Celery beat:

```python
from celery.schedules import crontab

app.conf.beat_schedule = {
    # ... existing tasks ...

    # Analyze suspicious activity every hour
    'analyze-suspicious-activity': {
        'task': 'apps.audit.tasks.analyze_suspicious_activity',
        'schedule': crontab(minute=0),  # Every hour
    },

    # Archive old audit logs daily at 2 AM
    'archive-old-audit-logs': {
        'task': 'apps.audit.tasks.archive_old_audit_logs',
        'schedule': crontab(hour=2, minute=0),  # Daily at 2 AM
    },

    # Clean up old data access logs weekly
    'cleanup-data-access-logs': {
        'task': 'apps.audit.tasks.cleanup_old_data_access_logs',
        'schedule': crontab(day_of_week=0, hour=3, minute=0),  # Sunday at 3 AM
    },

    # Review unreviewed critical events daily
    'review-unreviewed-critical': {
        'task': 'apps.audit.tasks.review_unreviewed_critical_events',
        'schedule': crontab(hour=9, minute=0),  # Daily at 9 AM
    },
}
```

## Step 5: Environment Variables

Add these to your `.env` file:

```bash
# Audit Logging
AUDIT_ENABLED=true
AUDIT_LOG_RETENTION_DAYS=2555  # 7 years
DATA_ACCESS_LOG_RETENTION_DAYS=365  # 1 year
AUDIT_LOG_REQUEST_BODY=false

# Security Alerts
SECURITY_ALERT_EMAILS=security@example.com,admin@example.com
ADMIN_EMAILS=admin@example.com,manager@example.com
```

## Step 6: Create Admin Superuser (if needed)

If you don't have an admin user yet:

```bash
python manage.py createsuperuser
```

## Step 7: Test the Integration

### Test 1: Verify Installation

```bash
python manage.py check
```

### Test 2: Access Admin Interface

1. Start the development server:
   ```bash
   python manage.py runserver
   ```

2. Navigate to: http://localhost:8000/admin/audit/auditlog/

3. You should see the audit logs admin interface

### Test 3: Test Automatic Logging

Log in to the admin or API - this should create audit logs automatically.

### Test 4: Test API Endpoints

```bash
# Get your activity
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/audit/logs/my-activity/

# Get analytics (admin only)
curl -H "Authorization: Bearer ADMIN_TOKEN" \
  http://localhost:8000/api/v1/audit/analytics/
```

## What Gets Logged Automatically

The audit system automatically logs:

1. **Authentication Events** (via signals)
   - User login/logout
   - Failed login attempts
   - Password changes

2. **Model Changes** (via signals)
   - Transaction creation and status changes
   - Commission creation, approval, and payment
   - Agent approval, suspension, termination
   - User role changes
   - Payout creation and completion

3. **HTTP Requests** (via middleware)
   - POST/PUT/PATCH/DELETE requests
   - Security events (401, 403 errors)
   - Failed actions

## Next Steps

See [README.md](./README.md) for:
- Usage examples
- Manual logging
- Decorators
- Best practices
- Compliance information
