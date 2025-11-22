# Production Deployment Guide for ReAnalytics & Consulting

## Table of Contents

1. [Pre-Deployment Checklist](#pre-deployment-checklist)
2. [Environment Configuration](#environment-configuration)
3. [Logging Configuration](#logging-configuration)
4. [Security Hardening](#security-hardening)
5. [Performance Optimization](#performance-optimization)
6. [Monitoring & Alerting](#monitoring--alerting)
7. [Database Configuration](#database-configuration)
8. [Caching Strategy](#caching-strategy)
9. [Static Files & Media](#static-files--media)
10. [Backup & Disaster Recovery](#backup--disaster-recovery)
11. [Deployment Workflow](#deployment-workflow)
12. [Post-Deployment Tasks](#post-deployment-tasks)

---

## Pre-Deployment Checklist

### Code Quality
- [ ] All tests passing (>90% coverage)
- [ ] No critical security vulnerabilities
- [ ] Code reviewed and approved
- [ ] Database migrations tested
- [ ] API documentation up-to-date

### Configuration
- [ ] All environment variables set
- [ ] Secret keys rotated
- [ ] Debug mode disabled
- [ ] Allowed hosts configured
- [ ] HTTPS enforced
- [ ] CORS configured properly

### Third-Party Services
- [ ] Stripe production keys configured
- [ ] PayPal production credentials set
- [ ] QuickBooks OAuth configured
- [ ] Email service (Brevo) configured
- [ ] Sentry error tracking configured
- [ ] Database backups configured

### Infrastructure
- [ ] Database provisioned (PostgreSQL 15+)
- [ ] Redis instance configured
- [ ] Celery workers deployed
- [ ] Celery Beat scheduler running
- [ ] Load balancer configured
- [ ] SSL certificates installed

---

## Environment Configuration

### Production Environment Variables

Create `/opt/reanalytics/.env.production`:

```bash
# ========================================
# Django Core Settings
# ========================================
SECRET_KEY=<generate-new-secret-key-minimum-50-chars>
DEBUG=False
ALLOWED_HOSTS=api.reanalytics.com,www.reanalytics.com
DJANGO_SETTINGS_MODULE=config.settings

# ========================================
# Database (PostgreSQL)
# ========================================
DATABASE_URL=postgresql://reanalytics_user:STRONG_PASSWORD@db-server:5432/reanalytics_prod

# Connection pooling
DB_CONN_MAX_AGE=600
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=10

# ========================================
# Redis
# ========================================
REDIS_URL=redis://:REDIS_PASSWORD@redis-server:6379/0

# ========================================
# Celery
# ========================================
CELERY_BROKER_URL=redis://:REDIS_PASSWORD@redis-server:6379/1
CELERY_RESULT_BACKEND=redis://:REDIS_PASSWORD@redis-server:6379/2
CELERY_TASK_ALWAYS_EAGER=False

# ========================================
# Security
# ========================================
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=True
SECURE_HSTS_PRELOAD=True
SECURE_CONTENT_TYPE_NOSNIFF=True
SECURE_BROWSER_XSS_FILTER=True
X_FRAME_OPTIONS=DENY

# ========================================
# CORS
# ========================================
CORS_ALLOWED_ORIGINS=https://app.reanalytics.com,https://www.reanalytics.com
CORS_ALLOW_CREDENTIALS=True

# ========================================
# Frontend
# ========================================
FRONTEND_URL=https://app.reanalytics.com

# ========================================
# Email (Brevo/Sendinblue)
# ========================================
BREVO_API_KEY=<production-api-key>
DEFAULT_FROM_EMAIL=noreply@reanalytics.com
ADMIN_EMAIL=admin@reanalytics.com
SECURITY_ALERT_EMAILS=security@reanalytics.com,admin@reanalytics.com

# ========================================
# Payment Providers
# ========================================
# Stripe
STRIPE_PUBLIC_KEY=pk_live_<your-live-key>
STRIPE_SECRET_KEY=sk_live_<your-live-key>
STRIPE_WEBHOOK_SECRET=whsec_<your-webhook-secret>

# PayPal
PAYPAL_MODE=live
PAYPAL_CLIENT_ID=<production-client-id>
PAYPAL_CLIENT_SECRET=<production-client-secret>
PAYPAL_WEBHOOK_ID=<webhook-id>

# ========================================
# QuickBooks
# ========================================
QUICKBOOKS_CLIENT_ID=<production-client-id>
QUICKBOOKS_CLIENT_SECRET=<production-client-secret>
QUICKBOOKS_ENVIRONMENT=production
QUICKBOOKS_REDIRECT_URI=https://api.reanalytics.com/api/v1/quickbooks/callback
QUICKBOOKS_WEBHOOK_VERIFIER_TOKEN=<webhook-token>

# ========================================
# Monitoring & Logging
# ========================================
SENTRY_DSN=https://<sentry-dsn>@sentry.io/<project-id>
SENTRY_ENVIRONMENT=production
LOG_LEVEL=INFO

# ========================================
# Static Files & Media
# ========================================
AWS_ACCESS_KEY_ID=<aws-access-key>
AWS_SECRET_ACCESS_KEY=<aws-secret-key>
AWS_STORAGE_BUCKET_NAME=reanalytics-media-prod
AWS_S3_REGION_NAME=us-east-1
AWS_S3_CUSTOM_DOMAIN=cdn.reanalytics.com

# ========================================
# Audit & Compliance
# ========================================
AUDIT_ENABLED=True
AUDIT_LOG_RETENTION_DAYS=2555
DATA_ACCESS_LOG_RETENTION_DAYS=365

# ========================================
# Performance
# ========================================
CACHE_MIDDLEWARE_SECONDS=600
DATABASE_QUERY_TIMEOUT=30
```

### Generate Secret Key

```python
from django.core.management.utils import get_random_secret_key
print(get_random_secret_key())
```

---

## Logging Configuration

### Enhanced Logging Settings

Add to `config/settings.py`:

```python
import os
from pathlib import Path

# Logging directory
LOG_DIR = Path('/var/log/reanalytics')
LOG_DIR.mkdir(parents=True, exist_ok=True)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
        'json': {
            '()': 'pythonjsonlogger.jsonlogger.JsonFormatter',
            'format': '%(asctime)s %(name)s %(levelname)s %(message)s'
        },
    },
    'filters': {
        'require_debug_false': {
            '()': 'django.utils.log.RequireDebugFalse',
        },
        'require_debug_true': {
            '()': 'django.utils.log.RequireDebugTrue',
        },
    },
    'handlers': {
        'console': {
            'level': 'DEBUG',
            'class': 'logging.StreamHandler',
            'formatter': 'simple' if DEBUG else 'json',
        },
        'file_general': {
            'level': 'INFO',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': LOG_DIR / 'reanalytics.log',
            'maxBytes': 10 * 1024 * 1024,  # 10 MB
            'backupCount': 10,
            'formatter': 'verbose',
        },
        'file_errors': {
            'level': 'ERROR',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': LOG_DIR / 'errors.log',
            'maxBytes': 10 * 1024 * 1024,  # 10 MB
            'backupCount': 10,
            'formatter': 'verbose',
        },
        'file_security': {
            'level': 'WARNING',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': LOG_DIR / 'security.log',
            'maxBytes': 10 * 1024 * 1024,  # 10 MB
            'backupCount': 10,
            'formatter': 'verbose',
        },
        'file_celery': {
            'level': 'INFO',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': LOG_DIR / 'celery.log',
            'maxBytes': 10 * 1024 * 1024,  # 10 MB
            'backupCount': 10,
            'formatter': 'verbose',
        },
        'file_api': {
            'level': 'INFO',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': LOG_DIR / 'api.log',
            'maxBytes': 10 * 1024 * 1024,  # 10 MB
            'backupCount': 10,
            'formatter': 'verbose',
        },
        'sentry': {
            'level': 'ERROR',
            'class': 'sentry_sdk.integrations.logging.EventHandler',
            'filters': ['require_debug_false'],
        },
        'mail_admins': {
            'level': 'ERROR',
            'class': 'django.utils.log.AdminEmailHandler',
            'filters': ['require_debug_false'],
            'include_html': True,
        },
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'file_general', 'file_errors'],
            'level': env('LOG_LEVEL', default='INFO'),
            'propagate': False,
        },
        'django.request': {
            'handlers': ['file_api', 'file_errors', 'mail_admins', 'sentry'],
            'level': 'ERROR',
            'propagate': False,
        },
        'django.security': {
            'handlers': ['file_security', 'mail_admins', 'sentry'],
            'level': 'WARNING',
            'propagate': False,
        },
        'celery': {
            'handlers': ['console', 'file_celery', 'file_errors'],
            'level': 'INFO',
            'propagate': False,
        },
        'apps': {
            'handlers': ['console', 'file_general', 'file_errors'],
            'level': 'INFO',
            'propagate': False,
        },
        'apps.commissions': {
            'handlers': ['file_general', 'file_errors'],
            'level': 'DEBUG',  # More verbose for critical business logic
            'propagate': False,
        },
        'apps.payments': {
            'handlers': ['file_general', 'file_errors'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'apps.audit': {
            'handlers': ['file_security', 'file_errors'],
            'level': 'INFO',
            'propagate': False,
        },
    },
    'root': {
        'handlers': ['console', 'file_general', 'file_errors'],
        'level': 'INFO',
    },
}
```

### Log Rotation with logrotate

Create `/etc/logrotate.d/reanalytics`:

```
/var/log/reanalytics/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 0640 www-data www-data
    sharedscripts
    postrotate
        systemctl reload reanalytics
    endscript
}
```

---

## Security Hardening

### Settings Updates

```python
# Security middleware (ensure order)
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # Static files
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'apps.audit.middleware.AuditMiddleware',  # Custom audit
]

# Security settings
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000  # 1 year
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_BROWSER_XSS_FILTER = True
    X_FRAME_OPTIONS = 'DENY'
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 12}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Session security
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_AGE = 1209600  # 2 weeks

# CSRF
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = 'Lax'
CSRF_TRUSTED_ORIGINS = [
    'https://app.reanalytics.com',
    'https://www.reanalytics.com',
]
```

### Rate Limiting

Add to REST_FRAMEWORK settings:

```python
REST_FRAMEWORK = {
    ...
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/hour',
        'user': '1000/hour',
        'burst': '60/minute',
    },
}
```

---

## Performance Optimization

### Database Connection Pooling

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': env('DB_NAME'),
        'USER': env('DB_USER'),
        'PASSWORD': env('DB_PASSWORD'),
        'HOST': env('DB_HOST'),
        'PORT': env.int('DB_PORT', default=5432),
        'CONN_MAX_AGE': env.int('DB_CONN_MAX_AGE', default=600),
        'OPTIONS': {
            'connect_timeout': 10,
            'options': '-c statement_timeout=30000',  # 30 seconds
        },
    }
}
```

### Caching Configuration

```python
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': REDIS_URL,
        'KEY_PREFIX': 'reanalytics_prod',
        'TIMEOUT': 300,  # 5 minutes
        'OPTIONS': {
            'MAX_ENTRIES': 10000,
            'parser_class': 'redis.connection.HiredisParser',
            'pool_class': 'redis.BlockingConnectionPool',
            'pool_class_kwargs': {
                'max_connections': 50,
                'timeout': 20,
            },
        },
    },
    'sessions': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': REDIS_URL,
        'KEY_PREFIX': 'session',
        'TIMEOUT': 1209600,  # 2 weeks
    },
}

# Use cache for sessions
SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
SESSION_CACHE_ALIAS = 'sessions'
```

### Query Optimization

Enable persistent connections and query logging in production:

```python
# Log slow queries
if not DEBUG:
    LOGGING['handlers']['file_slow_queries'] = {
        'level': 'DEBUG',
        'class': 'logging.handlers.RotatingFileHandler',
        'filename': LOG_DIR / 'slow_queries.log',
        'maxBytes': 10 * 1024 * 1024,
        'backupCount': 5,
        'formatter': 'verbose',
    }

    LOGGING['loggers']['django.db.backends'] = {
        'handlers': ['file_slow_queries'],
        'level': 'DEBUG',
        'filters': ['require_debug_false'],
        'propagate': False,
    }
```

---

## Monitoring & Alerting

### Sentry Integration

Already configured in settings. Verify initialization:

```python
# config/settings.py
import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration
from sentry_sdk.integrations.celery import CeleryIntegration
from sentry_sdk.integrations.redis import RedisIntegration

if SENTRY_DSN:
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        integrations=[
            DjangoIntegration(),
            CeleryIntegration(),
            RedisIntegration(),
        ],
        environment=env('SENTRY_ENVIRONMENT', default='production'),
        traces_sample_rate=0.1,  # 10% of transactions
        profiles_sample_rate=0.1,  # 10% of transactions
        send_default_pii=False,  # Don't send PII
        before_send=filter_sensitive_data,  # Custom filter
    )

def filter_sensitive_data(event, hint):
    """Remove sensitive data from Sentry events"""
    # Remove passwords
    if 'request' in event and 'data' in event['request']:
        data = event['request']['data']
        if isinstance(data, dict):
            for key in ['password', 'token', 'secret', 'api_key']:
                if key in data:
                    data[key] = '[Filtered]'
    return event
```

### Health Check Endpoint

Create comprehensive health check:

```python
# apps/core/views.py
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django.db import connection
from django.core.cache import cache
import redis

@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    """Comprehensive health check for monitoring"""
    health = {
        'status': 'healthy',
        'checks': {},
        'version': '1.0.0',
    }

    # Database check
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
        health['checks']['database'] = 'ok'
    except Exception as e:
        health['checks']['database'] = f'error: {str(e)}'
        health['status'] = 'unhealthy'

    # Cache check
    try:
        cache.set('health_check', 'ok', 10)
        cache.get('health_check')
        health['checks']['cache'] = 'ok'
    except Exception as e:
        health['checks']['cache'] = f'error: {str(e)}'
        health['status'] = 'degraded'

    # Celery check (simple)
    try:
        from celery import current_app
        stats = current_app.control.inspect().stats()
        health['checks']['celery'] = 'ok' if stats else 'no workers'
    except Exception as e:
        health['checks']['celery'] = f'error: {str(e)}'
        health['status'] = 'degraded'

    status_code = 200 if health['status'] == 'healthy' else 503
    return Response(health, status=status_code)
```

### Monitoring Tools

**Application Performance Monitoring (APM)**:
- Sentry Performance
- New Relic (optional)
- DataDog (optional)

**Infrastructure Monitoring**:
- Prometheus + Grafana
- CloudWatch (if using AWS)
- Uptime monitoring (UptimeRobot, Pingdom)

---

## Database Configuration

### PostgreSQL Tuning

```sql
-- /etc/postgresql/15/main/postgresql.conf

# Memory
shared_buffers = 4GB
effective_cache_size = 12GB
maintenance_work_mem = 1GB
work_mem = 64MB

# Connections
max_connections = 200

# WAL
wal_buffers = 16MB
checkpoint_completion_target = 0.9

# Query planner
random_page_cost = 1.1
effective_io_concurrency = 200

# Logging
log_statement = 'mod'
log_duration = on
log_line_prefix = '%t [%p]: user=%u,db=%d,app=%a,client=%h '
log_min_duration_statement = 1000  # Log queries > 1 second
```

### Database Backups

```bash
#!/bin/bash
# /usr/local/bin/backup-postgres.sh

BACKUP_DIR=/var/backups/reanalytics
DATE=$(date +%Y%m%d_%H%M%S)
FILENAME="reanalytics_${DATE}.sql.gz"

# Create backup
pg_dump -U reanalytics_user reanalytics_prod | gzip > "$BACKUP_DIR/$FILENAME"

# Upload to S3
aws s3 cp "$BACKUP_DIR/$FILENAME" s3://reanalytics-backups/database/

# Keep only last 30 days locally
find $BACKUP_DIR -name "reanalytics_*.sql.gz" -mtime +30 -delete

# Verify backup
if [ -f "$BACKUP_DIR/$FILENAME" ]; then
    echo "Backup successful: $FILENAME"
else
    echo "Backup failed!" | mail -s "Database Backup Failed" admin@reanalytics.com
    exit 1
fi
```

Schedule with cron:
```
0 2 * * * /usr/local/bin/backup-postgres.sh
```

---

## Deployment Workflow

### Using Docker

```dockerfile
# Dockerfile
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1
ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    postgresql-client \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN python manage.py collectstatic --noinput

EXPOSE 8000

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "4"]
```

```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  web:
    build: .
    command: gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 4
    volumes:
      - static_volume:/app/staticfiles
      - media_volume:/app/media
    env_file:
      - .env.production
    depends_on:
      - db
      - redis

  celery_worker:
    build: .
    command: celery -A config worker -l info -Q default,critical,low_priority
    env_file:
      - .env.production
    depends_on:
      - db
      - redis

  celery_beat:
    build: .
    command: celery -A config beat -l info
    env_file:
      - .env.production
    depends_on:
      - db
      - redis

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - static_volume:/app/staticfiles
      - media_volume:/app/media
    depends_on:
      - web

volumes:
  static_volume:
  media_volume:
```

---

## Post-Deployment Tasks

1. **Verify Services**:
```bash
# Check health
curl https://api.reanalytics.com/api/v1/core/health/

# Check API docs
curl https://api.reanalytics.com/api/docs/

# Test authentication
curl -X POST https://api.reanalytics.com/api/v1/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@example.com","password":"password"}'
```

2. **Monitor Logs**:
```bash
tail -f /var/log/reanalytics/*.log
```

3. **Test Webhooks**:
- Stripe: Create test payment
- PayPal: Create test order
- QuickBooks: Trigger sync

4. **Performance Testing**:
- Load testing with Locust
- Monitor database queries
- Check cache hit rates
- Verify Celery task processing

5. **Security Scan**:
- Run security audit
- SSL certificate check
- Vulnerability scan

---

## Summary

Your production environment should have:
- ✅ HTTPS enforced
- ✅ Comprehensive logging
- ✅ Error monitoring (Sentry)
- ✅ Database backups
- ✅ Caching configured
- ✅ Celery workers running
- ✅ Security hardening complete
- ✅ Rate limiting active
- ✅ Health checks in place
- ✅ Monitoring configured

**Last Updated**: 2024-11-21
