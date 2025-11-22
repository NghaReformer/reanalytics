# ReAnalytics Backend Deployment Runbook

## Table of Contents
- [Pre-Deployment Checklist](#pre-deployment-checklist)
- [Deployment Steps](#deployment-steps)
- [Post-Deployment Validation](#post-deployment-validation)
- [Rollback Procedures](#rollback-procedures)
- [Troubleshooting](#troubleshooting)
- [Maintenance Tasks](#maintenance-tasks)
- [Emergency Contacts](#emergency-contacts)

---

## Pre-Deployment Checklist

### Code Readiness
- [ ] All tests passing (`pytest` with >90% coverage)
- [ ] Code reviewed and approved
- [ ] No sensitive data in code or commits
- [ ] Version tagged in git (e.g., `v1.0.0`)
- [ ] `CHANGELOG.md` updated
- [ ] Database migrations created and tested
- [ ] Static files collected and tested
- [ ] API documentation generated

### Environment Setup
- [ ] Production server provisioned (minimum: 2GB RAM, 2 CPU cores, 20GB disk)
- [ ] PostgreSQL 15+ installed and configured
- [ ] Redis 7+ installed and configured
- [ ] Python 3.12+ installed
- [ ] Domain DNS configured and propagated
- [ ] SSL certificates obtained (Let's Encrypt or purchased)
- [ ] Firewall configured (ports 80, 443 open; 22 for SSH)
- [ ] Backup storage configured

### Configuration Files
- [ ] `.env` file created with production values (copy from `.env.example`)
- [ ] All secret keys generated (`SECRET_KEY` minimum 50 characters)
- [ ] Stripe/PayPal production keys configured
- [ ] Email service configured and tested
- [ ] CORS origins configured correctly
- [ ] `ALLOWED_HOSTS` configured with production domain(s)
- [ ] `DEBUG=False` in production

### Database
- [ ] PostgreSQL database created
- [ ] Database user created with proper permissions
- [ ] Database connection tested from app server
- [ ] Database backups configured (automated daily)
- [ ] Connection pooling configured (pgBouncer optional)

### Third-Party Services
- [ ] Stripe account configured with production keys
- [ ] Stripe webhooks configured and tested
- [ ] PayPal account configured (if using)
- [ ] PayPal webhooks configured (if using)
- [ ] QuickBooks app credentials obtained (if using)
- [ ] Sentry project created for error tracking
- [ ] Email service configured (Brevo/SMTP)
- [ ] Email templates tested

---

## Deployment Steps

### Option A: Docker Deployment (Recommended)

#### Step 1: Server Preparation

```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Verify installations
docker --version
docker-compose --version
```

#### Step 2: Deploy Application

```bash
# Create application directory
sudo mkdir -p /opt/reanalytics
cd /opt/reanalytics

# Clone repository
sudo git clone https://github.com/yourusername/reanalytics.git .
cd backend

# Create .env file from template
sudo cp .env.example .env
sudo nano .env  # Fill in production values

# Set proper ownership
sudo chown -R www-data:www-data /opt/reanalytics

# Build and start containers
sudo docker-compose -f docker-compose.prod.yml build
sudo docker-compose -f docker-compose.prod.yml up -d

# Wait for services to start
sleep 10

# Run database migrations
sudo docker-compose -f docker-compose.prod.yml exec web python manage.py migrate

# Collect static files
sudo docker-compose -f docker-compose.prod.yml exec web python manage.py collectstatic --noinput

# Create superuser
sudo docker-compose -f docker-compose.prod.yml exec web python manage.py createsuperuser

# Verify containers are running
sudo docker-compose -f docker-compose.prod.yml ps
```

#### Step 3: Configure Nginx Reverse Proxy

Create `/etc/nginx/sites-available/reanalytics`:

```nginx
upstream reanalytics_backend {
    server 127.0.0.1:8000;
    # For multiple workers, add more servers:
    # server 127.0.0.1:8001;
    # server 127.0.0.1:8002;
}

# HTTP -> HTTPS redirect
server {
    listen 80;
    listen [::]:80;
    server_name yourdomain.com www.yourdomain.com;

    # Allow Let's Encrypt verification
    location /.well-known/acme-challenge/ {
        root /var/www/certbot;
    }

    location / {
        return 301 https://$server_name$request_uri;
    }
}

# HTTPS server
server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name yourdomain.com www.yourdomain.com;

    # SSL certificates (Let's Encrypt)
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

    # SSL configuration (Mozilla Modern)
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers 'ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384';
    ssl_prefer_server_ciphers off;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;
    ssl_stapling on;
    ssl_stapling_verify on;

    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    add_header X-Frame-Options "DENY" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    # Max upload size
    client_max_body_size 100M;

    # Timeouts
    proxy_connect_timeout 300s;
    proxy_send_timeout 300s;
    proxy_read_timeout 300s;

    # Static files
    location /static/ {
        alias /opt/reanalytics/backend/staticfiles/;
        expires 30d;
        add_header Cache-Control "public, immutable";
        access_log off;
    }

    # Media files
    location /media/ {
        alias /opt/reanalytics/backend/media/;
        expires 7d;
        add_header Cache-Control "public";
    }

    # Proxy to Django application
    location / {
        proxy_pass http://reanalytics_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-Host $server_name;
        proxy_redirect off;
    }

    # Health check endpoint (for load balancers)
    location /api/v1/core/health/ {
        proxy_pass http://reanalytics_backend;
        access_log off;
    }
}
```

Enable site and reload Nginx:

```bash
# Test configuration
sudo nginx -t

# Enable site
sudo ln -s /etc/nginx/sites-available/reanalytics /etc/nginx/sites-enabled/

# Reload Nginx
sudo systemctl reload nginx
```

#### Step 4: Obtain SSL Certificate (Let's Encrypt)

```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx -y

# Obtain certificate
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com

# Test auto-renewal
sudo certbot renew --dry-run

# Verify cron job for auto-renewal
sudo systemctl status certbot.timer
```

---

### Option B: Manual Deployment (Without Docker)

#### Step 1: Server Preparation

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install dependencies
sudo apt install -y python3.12 python3.12-venv python3-pip postgresql-client redis-tools nginx supervisor git

# Install system libraries
sudo apt install -y build-essential libpq-dev python3-dev
```

#### Step 2: Application Setup

```bash
# Create application directory
sudo mkdir -p /opt/reanalytics
cd /opt/reanalytics

# Clone repository
sudo git clone https://github.com/yourusername/reanalytics.git .
cd backend

# Create virtual environment
python3.12 -m venv venv
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
nano .env  # Fill in production values

# Create necessary directories
mkdir -p logs media staticfiles

# Set ownership
sudo chown -R www-data:www-data /opt/reanalytics
```

#### Step 3: Database Setup

```bash
# Run migrations
python manage.py migrate

# Collect static files
python manage.py collectstatic --noinput

# Create superuser
python manage.py createsuperuser

# Load initial data (optional)
python manage.py seed_initial_data
```

#### Step 4: Configure Gunicorn

Create `/etc/supervisor/conf.d/reanalytics-gunicorn.conf`:

```ini
[program:reanalytics-gunicorn]
command=/opt/reanalytics/backend/venv/bin/gunicorn config.wsgi:application \
    --bind 127.0.0.1:8000 \
    --workers 4 \
    --worker-class sync \
    --timeout 300 \
    --max-requests 1000 \
    --max-requests-jitter 100 \
    --access-logfile /var/log/reanalytics/gunicorn-access.log \
    --error-logfile /var/log/reanalytics/gunicorn-error.log \
    --log-level info
directory=/opt/reanalytics/backend
user=www-data
group=www-data
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/var/log/reanalytics/gunicorn-supervisor.log
environment=PATH="/opt/reanalytics/backend/venv/bin"
```

#### Step 5: Configure Celery Workers

Create `/etc/supervisor/conf.d/reanalytics-celery.conf`:

```ini
[program:reanalytics-celery-worker]
command=/opt/reanalytics/backend/venv/bin/celery -A config worker \
    --loglevel=info \
    --concurrency=4 \
    --max-tasks-per-child=1000
directory=/opt/reanalytics/backend
user=www-data
group=www-data
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/var/log/reanalytics/celery-worker.log
environment=PATH="/opt/reanalytics/backend/venv/bin"
stopwaitsecs=600

[program:reanalytics-celery-beat]
command=/opt/reanalytics/backend/venv/bin/celery -A config beat \
    --loglevel=info \
    --scheduler django_celery_beat.schedulers:DatabaseScheduler
directory=/opt/reanalytics/backend
user=www-data
group=www-data
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/var/log/reanalytics/celery-beat.log
environment=PATH="/opt/reanalytics/backend/venv/bin"
```

#### Step 6: Start Services

```bash
# Create log directory
sudo mkdir -p /var/log/reanalytics
sudo chown www-data:www-data /var/log/reanalytics

# Reload supervisor
sudo supervisorctl reread
sudo supervisorctl update

# Start all services
sudo supervisorctl start all

# Check status
sudo supervisorctl status
```

#### Step 7: Configure Nginx

Follow the same Nginx configuration as in Docker deployment (Step 3 above).

---

### Step 8: Configure Webhooks (Both Deployment Options)

#### Stripe Webhooks

1. Log in to Stripe Dashboard: https://dashboard.stripe.com/webhooks
2. Click "Add endpoint"
3. Endpoint URL: `https://yourdomain.com/api/v1/payments/stripe-webhook/`
4. Select events to listen for:
   - `payment_intent.succeeded`
   - `payment_intent.payment_failed`
   - `charge.refunded`
   - `customer.subscription.created`
   - `customer.subscription.updated`
   - `customer.subscription.deleted`
5. Copy the signing secret and add to `.env`:
   ```
   STRIPE_WEBHOOK_SECRET=whsec_xxxxxxxxxxxxx
   ```
6. Test webhook with Stripe CLI:
   ```bash
   stripe listen --forward-to https://yourdomain.com/api/v1/payments/stripe-webhook/
   stripe trigger payment_intent.succeeded
   ```

#### PayPal Webhooks (if using)

1. Log in to PayPal Developer Dashboard: https://developer.paypal.com/dashboard/webhooks
2. Create webhook
3. Webhook URL: `https://yourdomain.com/api/v1/payments/paypal-webhook/`
4. Select events:
   - `PAYMENT.CAPTURE.COMPLETED`
   - `PAYMENT.CAPTURE.DENIED`
   - `PAYMENT.CAPTURE.REFUNDED`
5. Copy webhook ID and add to `.env`:
   ```
   PAYPAL_WEBHOOK_ID=xxxxxxxxxxxxx
   ```

---

## Post-Deployment Validation

### Step 1: Health Check

```bash
# Check API health
curl https://yourdomain.com/api/v1/core/health/

# Expected response:
# {"status":"healthy","database":"connected","redis":"connected",...}
```

If you receive a `503` error, check:
- Database connectivity
- Redis connectivity
- Application logs

### Step 2: Admin Access

1. Open browser: `https://yourdomain.com/admin/`
2. Log in with superuser credentials
3. Verify admin interface loads correctly
4. Check that models are visible

### Step 3: API Documentation

1. Open browser: `https://yourdomain.com/api/docs/`
2. Verify Swagger UI loads
3. Test an endpoint (e.g., login)

### Step 4: Test Authentication

```bash
# Test login endpoint
curl -X POST https://yourdomain.com/api/v1/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@example.com","password":"yourpassword"}'

# Expected: JSON with access_token and refresh_token
```

### Step 5: Test Rate Limiting

```bash
# Send 65 requests (should get 429 after 60)
for i in {1..65}; do
  curl -s https://yourdomain.com/api/v1/core/health/ \
    -o /dev/null \
    -w "%{http_code}\n"
done

# Should see: 200, 200, ..., 429 (after ~60 requests)
```

### Step 6: Verify Background Tasks

```bash
# Check Celery workers (Docker)
docker-compose -f docker-compose.prod.yml logs celery-worker

# Check Celery workers (Manual)
sudo supervisorctl status reanalytics-celery-worker
sudo tail -f /var/log/reanalytics/celery-worker.log
```

### Step 7: Test Email Delivery

```bash
# Using Django shell (Docker)
docker-compose -f docker-compose.prod.yml exec web python manage.py shell

# Using Django shell (Manual)
python manage.py shell

# In shell:
>>> from django.core.mail import send_mail
>>> send_mail(
...     'Test Email',
...     'This is a test message from ReAnalytics',
...     'noreply@yourdomain.com',
...     ['test@example.com'],
...     fail_silently=False,
... )
>>> # Check if email was sent successfully
```

### Step 8: Monitor Logs

```bash
# Docker logs
docker-compose -f docker-compose.prod.yml logs -f

# Manual deployment logs
sudo tail -f /var/log/reanalytics/gunicorn-error.log
sudo tail -f /var/log/reanalytics/celery-worker.log
sudo tail -f /var/log/nginx/error.log
```

---

## Rollback Procedures

### Rollback Application Code

#### Docker Deployment

```bash
# Stop containers
docker-compose -f docker-compose.prod.yml down

# Checkout previous version
cd /opt/reanalytics
git log --oneline  # Find previous commit/tag
git checkout <previous-tag>

# Rebuild and restart
cd backend
docker-compose -f docker-compose.prod.yml build
docker-compose -f docker-compose.prod.yml up -d

# Verify rollback
docker-compose -f docker-compose.prod.yml ps
```

#### Manual Deployment

```bash
# Stop services
sudo supervisorctl stop all

# Checkout previous version
cd /opt/reanalytics
git checkout <previous-tag>

# Restart services
sudo supervisorctl start all
sudo supervisorctl status
```

### Rollback Database Migrations

```bash
# List migrations
python manage.py showmigrations

# Rollback specific app to previous migration
python manage.py migrate <app_name> <migration_name>

# Example: Rollback agents app to migration 0003
python manage.py migrate agents 0003

# Rollback all apps to zero (DANGEROUS - use with caution)
# python manage.py migrate --fake agents zero
```

### Restore Database from Backup

```bash
# Stop application
sudo supervisorctl stop reanalytics-gunicorn

# Restore database
pg_restore -h localhost -U reanalytics -d reanalytics_db -c /path/to/backup.dump

# Restart application
sudo supervisorctl start reanalytics-gunicorn
```

---

## Troubleshooting

### Issue: 502 Bad Gateway

**Symptoms:** Nginx returns 502 error

**Possible Causes:**
- Gunicorn not running
- Wrong proxy_pass port in Nginx
- Application crashed

**Solution:**

```bash
# Docker: Check if web container is running
docker-compose -f docker-compose.prod.yml ps
docker-compose -f docker-compose.prod.yml logs web

# Manual: Check Gunicorn status
sudo supervisorctl status reanalytics-gunicorn

# Restart Gunicorn
sudo supervisorctl restart reanalytics-gunicorn

# Check logs
sudo tail -50 /var/log/reanalytics/gunicorn-error.log
```

### Issue: Database Connection Errors

**Symptoms:** "could not connect to server" or "connection refused"

**Solution:**

```bash
# Check PostgreSQL status
sudo systemctl status postgresql

# Test connection manually
psql -h localhost -U reanalytics -d reanalytics_db

# Check pg_hba.conf for connection permissions
sudo nano /etc/postgresql/15/main/pg_hba.conf

# Add line (if needed):
# host    reanalytics_db    reanalytics    127.0.0.1/32    md5

# Reload PostgreSQL
sudo systemctl reload postgresql

# Check connection from Django
python manage.py check_db_connections
```

### Issue: Static Files Not Loading

**Symptoms:** CSS/JS files return 404

**Solution:**

```bash
# Collect static files
python manage.py collectstatic --noinput --clear

# Verify static directory exists
ls -la /opt/reanalytics/backend/staticfiles/

# Check Nginx configuration
sudo nginx -t

# Verify permissions
sudo chown -R www-data:www-data /opt/reanalytics/backend/staticfiles/
```

### Issue: Celery Tasks Not Processing

**Symptoms:** Tasks stuck in "pending" status

**Solution:**

```bash
# Check Celery worker status
sudo supervisorctl status reanalytics-celery-worker

# Check Redis connection
redis-cli PING

# Restart Celery worker
sudo supervisorctl restart reanalytics-celery-worker

# Check worker logs
sudo tail -50 /var/log/reanalytics/celery-worker.log

# Inspect Redis queues
redis-cli
> LLEN celery
> LRANGE celery 0 -1
```

### Issue: High Memory Usage

**Symptoms:** Server running out of memory, OOM killer killing processes

**Solution:**

```bash
# Check memory usage
free -h
top

# Check which process is using memory
ps aux --sort=-%mem | head -10

# Restart services to free memory
sudo supervisorctl restart all

# Reduce Celery worker concurrency
# Edit /etc/supervisor/conf.d/reanalytics-celery.conf
# Change: --concurrency=4 to --concurrency=2

# Reduce Gunicorn workers
# Edit /etc/supervisor/conf.d/reanalytics-gunicorn.conf
# Change: --workers 4 to --workers 2

# Reload supervisor
sudo supervisorctl reread
sudo supervisorctl update
```

### Issue: Slow API Response Times

**Symptoms:** API endpoints taking >2 seconds to respond

**Solution:**

```bash
# Check database connection pool
python manage.py check_db_connections

# Check for slow queries
# In PostgreSQL:
psql -U reanalytics -d reanalytics_db -c "
SELECT pid, now() - query_start as duration, query
FROM pg_stat_activity
WHERE state = 'active'
AND now() - query_start > interval '2 seconds'
ORDER BY duration DESC;"

# Check Redis performance
redis-cli --latency

# Enable query logging (temporarily)
# Add to settings.py:
# LOGGING['loggers']['django.db.backends'] = {
#     'level': 'DEBUG',
#     'handlers': ['console'],
# }

# Monitor with django-debug-toolbar (in staging only)
```

---

## Maintenance Tasks

### Daily Tasks
- [ ] Check application logs for errors
- [ ] Monitor Sentry for new exceptions
- [ ] Review failed Celery tasks in admin
- [ ] Check disk space usage: `df -h`
- [ ] Verify backups completed successfully

### Weekly Tasks
- [ ] Review database performance metrics
- [ ] Analyze slow queries
- [ ] Check database backup integrity (test restore)
- [ ] Review security logs (failed login attempts)
- [ ] Update dependencies (security patches only)
- [ ] Review and clean up old logs

### Monthly Tasks
- [ ] Full security audit
- [ ] Review and rotate logs (logrotate)
- [ ] Database vacuum and analyze: `VACUUM ANALYZE;`
- [ ] Review and update SSL certificates (if needed)
- [ ] Performance load testing
- [ ] Disaster recovery drill
- [ ] Update Python packages: `pip list --outdated`
- [ ] Review API usage patterns and optimize

### Quarterly Tasks
- [ ] Full system upgrade (Django, PostgreSQL, etc.)
- [ ] Security penetration testing
- [ ] Review and optimize database indexes
- [ ] Review backup retention policy
- [ ] Capacity planning review
- [ ] Update documentation

---

## Emergency Contacts

### On-Call Team

**Primary On-Call (24/7):**
- Name: [Your Name]
- Phone: +1-xxx-xxx-xxxx
- Email: oncall@yourdomain.com

**Secondary On-Call (Escalation after 15 min):**
- Name: [Backup Name]
- Phone: +1-xxx-xxx-xxxx
- Email: backup@yourdomain.com

**Manager (Escalation after 30 min):**
- Name: [Manager Name]
- Phone: +1-xxx-xxx-xxxx
- Email: manager@yourdomain.com

### Service Providers

**Hosting Provider:**
- Company: [AWS/DigitalOcean/etc.]
- Support: support@provider.com
- Phone: 1-800-xxx-xxxx

**Database Hosting (if separate):**
- Company: [Provider]
- Support: support@provider.com
- Dashboard: https://dashboard.provider.com

**Error Tracking (Sentry):**
- Dashboard: https://sentry.io/organizations/your-org
- Support: support@sentry.io

**Payment Processors:**
- Stripe Support: https://support.stripe.com
- PayPal Support: https://www.paypal.com/businesshelp

---

## Appendix: Useful Commands

### Application Management

```bash
# Docker commands
docker-compose -f docker-compose.prod.yml ps              # List containers
docker-compose -f docker-compose.prod.yml logs -f         # View logs
docker-compose -f docker-compose.prod.yml restart         # Restart all
docker-compose -f docker-compose.prod.yml exec web bash   # Shell access

# Supervisor commands (manual deployment)
sudo supervisorctl status                     # Check status
sudo supervisorctl restart all                # Restart all services
sudo supervisorctl tail -f reanalytics-gunicorn    # View logs
sudo supervisorctl stop reanalytics-celery-worker  # Stop specific service
```

### Database Management

```bash
# Connect to database
psql -h localhost -U reanalytics -d reanalytics_db

# Django database commands
python manage.py dbshell                   # Open database shell
python manage.py migrate                   # Run migrations
python manage.py migrate --plan            # Show migration plan
python manage.py showmigrations            # List all migrations
python manage.py check_db_connections      # Check connection pool

# Database backup
pg_dump -h localhost -U reanalytics -Fc reanalytics_db > backup_$(date +%Y%m%d_%H%M%S).dump

# Database restore
pg_restore -h localhost -U reanalytics -d reanalytics_db -c backup.dump
```

### Cache Management

```bash
# Clear Django cache
python manage.py shell -c "from django.core.cache import cache; cache.clear()"

# Redis commands
redis-cli
> FLUSHDB          # Clear current database
> INFO stats       # View stats
> KEYS *           # List all keys (don't use in production!)
> GET key_name     # Get specific key
```

### Log Management

```bash
# View logs (Docker)
docker-compose -f docker-compose.prod.yml logs -f web
docker-compose -f docker-compose.prod.yml logs -f celery-worker
docker-compose -f docker-compose.prod.yml logs -f db

# View logs (Manual)
sudo tail -f /var/log/reanalytics/gunicorn-error.log
sudo tail -f /var/log/reanalytics/celery-worker.log
sudo tail -f /var/log/nginx/error.log
sudo journalctl -u nginx -f

# Search logs
sudo grep -i "error" /var/log/reanalytics/*.log
sudo grep "500" /var/log/nginx/access.log
```

### System Monitoring

```bash
# Resource usage
top                    # Real-time process monitor
htop                   # Better top (install: apt install htop)
free -h                # Memory usage
df -h                  # Disk usage
iostat                 # I/O statistics
netstat -tulpn         # Network connections

# Process management
ps aux | grep gunicorn
ps aux | grep celery
kill -HUP <pid>        # Graceful reload
kill -9 <pid>          # Force kill (last resort)
```

### Django Management

```bash
# User management
python manage.py createsuperuser           # Create admin user
python manage.py changepassword username   # Change password

# Static files
python manage.py collectstatic --noinput   # Collect static files
python manage.py collectstatic --clear     # Clear and collect

# Data seeding
python manage.py seed_initial_data         # Seed initial data
python manage.py seed_commission_config    # Seed commission config
python manage.py seed_branding             # Seed branding

# Testing
python manage.py test                      # Run tests
pytest                                     # Run with pytest
pytest --cov=. --cov-report=html          # With coverage

# Debugging
python manage.py shell                     # Django shell
python manage.py shell_plus                # Enhanced shell (django-extensions)
python manage.py check                     # Check for issues
python manage.py check --deploy            # Check deployment readiness
```

---

## Version History

- **v1.0.0** (2025-01-21) - Initial deployment runbook
- **v1.1.0** (TBD) - Updates after first production deployment

---

## Additional Resources

- **Django Documentation:** https://docs.djangoproject.com/
- **Django REST Framework:** https://www.django-rest-framework.org/
- **PostgreSQL Documentation:** https://www.postgresql.org/docs/
- **Redis Documentation:** https://redis.io/documentation
- **Nginx Documentation:** https://nginx.org/en/docs/
- **Docker Documentation:** https://docs.docker.com/
- **Celery Documentation:** https://docs.celeryproject.org/

---

**Last Updated:** 2025-01-21
**Maintained By:** ReAnalytics DevOps Team
