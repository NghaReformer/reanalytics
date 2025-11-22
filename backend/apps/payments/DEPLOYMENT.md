# Stripe Payment Integration - Deployment Guide

Production deployment checklist for Stripe payment integration.

## Pre-Deployment Checklist

### 1. Environment Configuration

- [ ] Live Stripe API keys obtained from Stripe Dashboard
- [ ] Webhook secret configured for production endpoint
- [ ] Environment variables set in production environment
- [ ] Database backup created
- [ ] Redis server configured and running
- [ ] Celery workers configured with supervisor/systemd

### 2. Security Review

- [ ] HTTPS enabled on production domain
- [ ] Webhook signature verification enabled
- [ ] Rate limiting configured for payment endpoints
- [ ] CORS settings reviewed
- [ ] CSP headers configured
- [ ] No sensitive data in logs
- [ ] API keys not in version control

### 3. Database

- [ ] Migrations tested in staging
- [ ] Database indexes created
- [ ] Backup strategy in place
- [ ] Connection pooling configured

### 4. Monitoring

- [ ] Sentry/error tracking configured
- [ ] Payment alerts configured
- [ ] Webhook failure alerts configured
- [ ] Payout failure alerts configured
- [ ] Application logging configured

## Deployment Steps

### 1. Update Requirements

```bash
pip install -r apps/payments/requirements.txt
```

### 2. Set Production Environment Variables

```bash
# .env.production
STRIPE_PUBLIC_KEY=pk_live_...
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...

# Email for alerts
ADMIN_EMAIL=admin@yourdomain.com
```

### 3. Run Migrations

```bash
python manage.py migrate payments
```

### 4. Collect Static Files

```bash
python manage.py collectstatic --noinput
```

### 5. Configure Stripe Webhook Endpoint

1. Go to https://dashboard.stripe.com/webhooks
2. Add endpoint: `https://yourdomain.com/api/v1/payments/stripe/webhook/`
3. Select all events from README.md
4. Copy webhook secret to environment

### 6. Start Services

```bash
# Start application server (gunicorn/uwsgi)
gunicorn config.wsgi:application --bind 0.0.0.0:8000

# Start Celery worker
celery -A config worker -l info -c 4

# Start Celery beat
celery -A config beat -l info
```

### 7. Verify Deployment

```bash
# Check health endpoint
curl https://yourdomain.com/api/health/

# Test webhook endpoint (returns 405 for GET)
curl https://yourdomain.com/api/v1/payments/stripe/webhook/

# Check admin panel
curl https://yourdomain.com/admin/
```

## Post-Deployment

### 1. Test Payment Flow

1. Create test payment with live keys
2. Verify webhook received
3. Check payment in admin
4. Verify commission calculation
5. Test refund flow

### 2. Monitor First Week

- [ ] Check error logs daily
- [ ] Monitor webhook processing
- [ ] Review payment success rate
- [ ] Check Celery queue lengths
- [ ] Monitor database performance

### 3. Configure Products

1. Create production products in Stripe
2. Set pricing tiers
3. Configure tax rates
4. Update frontend with price IDs

## Rollback Plan

If issues occur:

### 1. Disable Webhook

Temporarily disable in Stripe Dashboard

### 2. Stop Celery Processing

```bash
# Stop Celery workers
supervisorctl stop celery_worker
supervisorctl stop celery_beat
```

### 3. Revert Code

```bash
git checkout previous_version
python manage.py migrate payments <previous_migration>
```

### 4. Re-enable Previous Payment System

If applicable, switch back to previous provider

## Production Configuration

### Gunicorn

```python
# gunicorn.conf.py
workers = 4
worker_class = 'sync'
worker_connections = 1000
timeout = 120
keepalive = 5
```

### Celery Supervisor Config

```ini
[program:celery_worker]
command=/path/to/venv/bin/celery -A config worker -l info -c 4
directory=/path/to/project
user=www-data
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/var/log/celery/worker.log

[program:celery_beat]
command=/path/to/venv/bin/celery -A config beat -l info
directory=/path/to/project
user=www-data
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/var/log/celery/beat.log
```

### Nginx Configuration

```nginx
location /api/v1/payments/stripe/webhook/ {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;

    # Increase timeout for webhook processing
    proxy_read_timeout 60s;
}
```

## Monitoring

### Key Metrics to Track

1. **Payment Success Rate**
   - Target: > 95%
   - Alert if < 90%

2. **Webhook Processing Time**
   - Target: < 5 seconds
   - Alert if > 30 seconds

3. **Failed Payment Rate**
   - Target: < 5%
   - Alert if > 10%

4. **Refund Rate**
   - Target: < 2%
   - Alert if > 5%

5. **Payout Success Rate**
   - Target: > 98%
   - Alert if < 95%

### Logging

```python
# Configure in settings.py
LOGGING = {
    'loggers': {
        'apps.payments': {
            'handlers': ['file', 'sentry'],
            'level': 'INFO',
            'propagate': True,
        },
    },
}
```

## Troubleshooting

### High Webhook Failure Rate

1. Check Celery worker status
2. Review error logs
3. Check database connection pool
4. Verify Redis connectivity

### Slow Payment Processing

1. Check database query performance
2. Review Celery queue length
3. Check external API timeouts
4. Optimize database indexes

### Subscription Renewal Failures

1. Review dunning email delivery
2. Check subscription webhook processing
3. Verify payment method validity
4. Review error messages in admin

## Support

### Emergency Contacts

- Development Team: dev@yourdomain.com
- Stripe Support: https://support.stripe.com
- Database Admin: dba@yourdomain.com

### Useful Commands

```bash
# Check Celery status
celery -A config inspect active

# Monitor Celery
celery -A config events

# Check failed webhooks
python manage.py shell
>>> from apps.payments.models import StripeWebhookEvent
>>> StripeWebhookEvent.objects.filter(processed=False).count()

# Retry failed webhooks
>>> from apps.payments.tasks import process_stripe_webhook
>>> for event in StripeWebhookEvent.objects.filter(processed=False):
...     process_stripe_webhook.delay(event.data)
```

## Maintenance

### Regular Tasks

**Daily:**
- Review error logs
- Check webhook processing rate
- Monitor payment success rate

**Weekly:**
- Review refund requests
- Check payout status
- Database cleanup of old events

**Monthly:**
- Review payment metrics
- Optimize database queries
- Update Stripe library if needed
- Security review

### Database Cleanup

```python
# Clean old webhook events (90+ days)
from apps.payments.models import StripeWebhookEvent
from django.utils import timezone
from datetime import timedelta

cutoff = timezone.now() - timedelta(days=90)
StripeWebhookEvent.objects.filter(
    processed=True,
    created_at__lt=cutoff
).delete()
```

## Security Updates

### Quarterly Review

- [ ] Update Stripe Python library
- [ ] Review API version compatibility
- [ ] Test webhook signature verification
- [ ] Review user permissions
- [ ] Audit payment logs
- [ ] Check for PCI compliance

## Success Criteria

Deployment is successful when:

1. ✅ All tests passing
2. ✅ Webhooks processing correctly
3. ✅ Payments completing successfully
4. ✅ Subscriptions renewing automatically
5. ✅ Refunds processing correctly
6. ✅ Payouts completing successfully
7. ✅ No critical errors in logs
8. ✅ Monitoring alerts configured
9. ✅ Admin can view all payment data
10. ✅ Documentation updated

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2025-11-21 | Initial deployment |
