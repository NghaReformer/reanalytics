# ReAnalytics Backend Monitoring & Observability Guide

## Table of Contents
- [Overview](#overview)
- [Application Logging](#application-logging)
- [Error Tracking (Sentry)](#error-tracking-sentry)
- [Application Metrics (Prometheus)](#application-metrics-prometheus)
- [Visualization (Grafana)](#visualization-grafana)
- [Alerting Rules](#alerting-rules)
- [Health Checks](#health-checks)
- [Database Monitoring](#database-monitoring)
- [Performance Monitoring](#performance-monitoring)
- [Security Monitoring](#security-monitoring)
- [Backup Monitoring](#backup-monitoring)
- [Incident Response](#incident-response)
- [Useful Commands](#useful-commands)

---

## Overview

This guide covers comprehensive monitoring, logging, alerting, and observability for the ReAnalytics backend in production. Proper monitoring is critical for:

- **Proactive Issue Detection:** Catch problems before users notice
- **Performance Optimization:** Identify bottlenecks and slow queries
- **Capacity Planning:** Track resource usage trends
- **Security:** Detect unauthorized access attempts
- **Compliance:** Maintain audit trails
- **SLA Monitoring:** Ensure service level targets are met

---

## Application Logging

### Log Levels

Django uses standard Python logging levels:

- **DEBUG (10):** Detailed diagnostic information (development only)
- **INFO (20):** General informational messages
- **WARNING (30):** Warning messages for potentially harmful situations
- **ERROR (40):** Error events that might still allow the application to continue
- **CRITICAL (50):** Very severe error events that may cause the application to abort

### Log Locations

Production logs are stored in:

```
/var/log/reanalytics/
├── gunicorn-access.log      # HTTP request logs
├── gunicorn-error.log        # Application errors
├── celery-worker.log         # Background task execution
├── celery-beat.log           # Scheduled task logs
└── django.log                # Application-specific logs

/var/log/nginx/
├── access.log                # Nginx access logs
└── error.log                 # Nginx errors
```

### Viewing Logs in Real-Time

```bash
# All ReAnalytics logs
sudo tail -f /var/log/reanalytics/*.log

# Application errors only
sudo tail -f /var/log/reanalytics/gunicorn-error.log

# Failed Celery tasks
sudo grep -i "Task.*raised exception" /var/log/reanalytics/celery-worker.log

# Slow queries (if enabled in settings)
sudo grep "SLOW QUERY" /var/log/reanalytics/django.log

# HTTP 500 errors
sudo grep " 500 " /var/log/nginx/access.log

# Recent errors (last 50 lines)
sudo tail -50 /var/log/reanalytics/gunicorn-error.log
```

### Searching Logs

```bash
# Find all errors in the last hour
sudo find /var/log/reanalytics/ -name "*.log" -mmin -60 -exec grep -i "error" {} +

# Count 500 errors today
sudo grep "$(date +%d/%b/%Y)" /var/log/nginx/access.log | grep " 500 " | wc -l

# Find specific user's requests
sudo grep "user_id=123" /var/log/reanalytics/django.log

# Find all database connection errors
sudo grep -r "could not connect" /var/log/reanalytics/
```

### Log Rotation

Configure logrotate in `/etc/logrotate.d/reanalytics`:

```
/var/log/reanalytics/*.log {
    daily
    rotate 30
    compress
    delaycompress
    notifempty
    create 0640 www-data www-data
    sharedscripts
    postrotate
        supervisorctl restart reanalytics-gunicorn > /dev/null 2>&1 || true
        supervisorctl restart reanalytics-celery-worker > /dev/null 2>&1 || true
        supervisorctl restart reanalytics-celery-beat > /dev/null 2>&1 || true
    endscript
}
```

Test logrotate:

```bash
sudo logrotate -d /etc/logrotate.d/reanalytics  # Dry run
sudo logrotate -f /etc/logrotate.d/reanalytics  # Force rotation
```

---

## Error Tracking (Sentry)

### Setup

1. **Create Sentry Project:**
   - Visit https://sentry.io
   - Create new project: "reanalytics-backend"
   - Select "Django" as platform
   - Copy DSN

2. **Configure Environment:**
   ```bash
   # In .env file
   SENTRY_DSN=https://xxxxx@xxxxx.ingest.sentry.io/xxxxx
   SENTRY_ENVIRONMENT=production
   SENTRY_TRACES_SAMPLE_RATE=0.1  # 10% of transactions
   ```

3. **Test Integration:**
   ```python
   # Django shell
   python manage.py shell
   >>> import sentry_sdk
   >>> sentry_sdk.capture_message("Test message from production")
   >>> # Check Sentry dashboard for message
   ```

4. **Trigger Test Exception:**
   ```python
   >>> division_by_zero = 1 / 0
   >>> # Should appear in Sentry dashboard
   ```

### Features in Use

**Error Tracking:**
- Automatic exception capture from Django
- Stack traces with code context
- Request context (URL, method, headers)
- User context (ID, email, IP)

**Performance Monitoring:**
- Transaction traces for slow endpoints
- Database query performance
- External API call timing
- 10% sample rate to reduce overhead

**Release Tracking:**
- Tag errors with git commit SHA
- Compare error rates between releases
- Track regressions

**User Feedback:**
- Associate errors with specific users
- Track user impact
- Identify patterns

### Viewing Errors

**Sentry Dashboard:**
- URL: https://sentry.io/organizations/your-org/issues/
- View unresolved issues
- Filter by environment (production, staging)
- See frequency graphs
- Stack traces with source code

**Email Alerts:**
- Configured for new issues
- Daily digest of unresolved issues
- Can customize alert rules

**Slack Integration:**
- Real-time critical error notifications
- Configure webhook in Sentry settings

### Best Practices

1. **Mark Known Issues:** Resolve or ignore known issues to reduce noise
2. **Set Up Alerts:** Critical errors → PagerDuty, warnings → Slack
3. **Add Context:** Use `sentry_sdk.set_context()` for custom data
4. **Tag Releases:** Tag each deployment with git SHA
5. **Monitor Trends:** Check dashboard daily for new patterns

---

## Application Metrics (Prometheus)

### Install django-prometheus

```bash
# Add to requirements.txt (already included in dependencies)
pip install django-prometheus
```

### Configure Django

Add to `settings.py`:

```python
INSTALLED_APPS = [
    'django_prometheus',  # Add at the beginning
    # ... other apps
]

MIDDLEWARE = [
    'django_prometheus.middleware.PrometheusBeforeMiddleware',
    # ... other middleware
    'django_prometheus.middleware.PrometheusAfterMiddleware',
]
```

Add metrics endpoint to `config/urls.py`:

```python
urlpatterns = [
    path('', include('django_prometheus.urls')),
    # ... other urls
]
```

### Key Metrics Collected

**HTTP Metrics:**
- `django_http_requests_total` - Total HTTP requests by method, path, status
- `django_http_requests_latency_seconds` - Request latency histogram
- `django_http_responses_total` - Responses by status code

**Database Metrics:**
- `django_db_execute_total` - Database queries executed
- `django_db_execute_errors_total` - Database query errors
- `django_db_connections_total` - Active database connections

**Model Metrics:**
- `django_model_inserts_total` - Model insertions by model name
- `django_model_updates_total` - Model updates
- `django_model_deletes_total` - Model deletions

**Cache Metrics:**
- `django_cache_hits_total` - Cache hits
- `django_cache_misses_total` - Cache misses

**Celery Metrics:**
- `celery_task_sent_total` - Tasks sent
- `celery_task_succeeded_total` - Successful tasks
- `celery_task_failed_total` - Failed tasks

### Install Prometheus Server

```bash
# Install Prometheus
cd /tmp
wget https://github.com/prometheus/prometheus/releases/latest/download/prometheus-*.linux-amd64.tar.gz
tar xvfz prometheus-*.linux-amd64.tar.gz
sudo mv prometheus-*/prometheus /usr/local/bin/
sudo mv prometheus-*/promtool /usr/local/bin/
sudo mkdir -p /etc/prometheus /var/lib/prometheus

# Create prometheus user
sudo useradd --no-create-home --shell /bin/false prometheus
sudo chown -R prometheus:prometheus /etc/prometheus /var/lib/prometheus
```

### Prometheus Configuration

Create `/etc/prometheus/prometheus.yml`:

```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s
  external_labels:
    cluster: 'reanalytics-production'

# Alertmanager configuration
alerting:
  alertmanagers:
    - static_configs:
        - targets: ['localhost:9093']

# Load rules once and periodically evaluate them
rule_files:
  - '/etc/prometheus/alerts.yml'

# Scrape configurations
scrape_configs:
  - job_name: 'reanalytics-backend'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics'
    scheme: https
    tls_config:
      insecure_skip_verify: true  # Use proper certs in production

  - job_name: 'postgresql'
    static_configs:
      - targets: ['localhost:9187']

  - job_name: 'redis'
    static_configs:
      - targets: ['localhost:9121']

  - job_name: 'node-exporter'
    static_configs:
      - targets: ['localhost:9100']
```

### Start Prometheus

Create systemd service `/etc/systemd/system/prometheus.service`:

```ini
[Unit]
Description=Prometheus
Wants=network-online.target
After=network-online.target

[Service]
User=prometheus
Group=prometheus
Type=simple
ExecStart=/usr/local/bin/prometheus \
  --config.file /etc/prometheus/prometheus.yml \
  --storage.tsdb.path /var/lib/prometheus/ \
  --web.console.templates=/etc/prometheus/consoles \
  --web.console.libraries=/etc/prometheus/console_libraries

[Install]
WantedBy=multi-user.target
```

Start service:

```bash
sudo systemctl daemon-reload
sudo systemctl start prometheus
sudo systemctl enable prometheus
sudo systemctl status prometheus
```

Access Prometheus UI: http://your-server:9090

---

## Visualization (Grafana)

### Install Grafana

```bash
# Add Grafana repository
sudo apt-get install -y software-properties-common
wget -q -O - https://packages.grafana.com/gpg.key | sudo apt-key add -
echo "deb https://packages.grafana.com/oss/deb stable main" | sudo tee /etc/apt/sources.list.d/grafana.list

# Install
sudo apt-get update
sudo apt-get install grafana

# Start service
sudo systemctl start grafana-server
sudo systemctl enable grafana-server
```

Access Grafana: http://your-server:3000 (default credentials: admin/admin)

### Add Prometheus Data Source

1. Log in to Grafana
2. Go to Configuration → Data Sources
3. Click "Add data source"
4. Select "Prometheus"
5. URL: `http://localhost:9090`
6. Click "Save & Test"

### Dashboard 1: Application Overview

Create new dashboard with the following panels:

**Panel 1: Request Rate**
```promql
rate(django_http_requests_total[5m])
```

**Panel 2: Response Time (p50, p95, p99)**
```promql
histogram_quantile(0.50, django_http_requests_latency_seconds_bucket)
histogram_quantile(0.95, django_http_requests_latency_seconds_bucket)
histogram_quantile(0.99, django_http_requests_latency_seconds_bucket)
```

**Panel 3: Error Rate**
```promql
rate(django_http_responses_total{status=~"5.."}[5m])
```

**Panel 4: HTTP Status Codes**
```promql
sum by (status) (rate(django_http_responses_total[5m]))
```

**Panel 5: Active Database Connections**
```promql
django_db_connections_total
```

**Panel 6: CPU Usage**
```promql
100 - (avg by (instance) (irate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)
```

**Panel 7: Memory Usage**
```promql
(node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes) / node_memory_MemTotal_bytes * 100
```

**Panel 8: Disk Usage**
```promql
100 - ((node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"}) * 100)
```

### Dashboard 2: Database Performance

**Panel 1: Query Rate**
```promql
rate(django_db_execute_total[5m])
```

**Panel 2: Query Errors**
```promql
rate(django_db_execute_errors_total[5m])
```

**Panel 3: Connection Pool Usage**
```promql
django_db_connections_total / django_db_max_connections * 100
```

**Panel 4: PostgreSQL Slow Queries**
```sql
-- Run in PostgreSQL monitoring dashboard
SELECT count(*) FROM pg_stat_activity WHERE state = 'active' AND now() - query_start > interval '5 seconds'
```

### Dashboard 3: Celery Workers

**Panel 1: Task Success Rate**
```promql
rate(celery_task_succeeded_total[5m])
```

**Panel 2: Task Failure Rate**
```promql
rate(celery_task_failed_total[5m])
```

**Panel 3: Active Workers**
```promql
celery_workers_total
```

**Panel 4: Queue Length**
```promql
celery_queue_length
```

### Dashboard 4: Business Metrics

Create custom Django metrics:

```python
# In apps/subscriptions/models.py
from prometheus_client import Counter, Gauge

subscription_created = Counter('subscriptions_created_total', 'Total subscriptions created')
subscription_cancelled = Counter('subscriptions_cancelled_total', 'Total subscriptions cancelled')
active_subscriptions = Gauge('subscriptions_active', 'Current active subscriptions')
```

**Panel 1: New Subscriptions (Today)**
```promql
increase(subscriptions_created_total[1d])
```

**Panel 2: Active Subscriptions**
```promql
subscriptions_active
```

**Panel 3: Revenue (Today)**
```promql
sum(increase(transactions_amount_total[1d]))
```

### Import Pre-built Dashboards

Grafana has a library of community dashboards:

1. **Django Prometheus Dashboard:**
   - Dashboard ID: 11710
   - https://grafana.com/grafana/dashboards/11710

2. **PostgreSQL Database Dashboard:**
   - Dashboard ID: 9628
   - https://grafana.com/grafana/dashboards/9628

3. **Redis Dashboard:**
   - Dashboard ID: 11835
   - https://grafana.com/grafana/dashboards/11835

4. **Node Exporter Dashboard:**
   - Dashboard ID: 1860
   - https://grafana.com/grafana/dashboards/1860

To import:
1. Go to Dashboards → Import
2. Enter dashboard ID
3. Select Prometheus data source
4. Click "Import"

---

## Alerting Rules

### Prometheus Alert Rules

Create `/etc/prometheus/alerts.yml`:

```yaml
groups:
  - name: reanalytics_alerts
    interval: 30s
    rules:
      # High error rate
      - alert: HighErrorRate
        expr: rate(django_http_responses_total{status=~"5.."}[5m]) > 0.05
        for: 5m
        labels:
          severity: critical
          service: reanalytics-backend
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value | humanize }} errors/second for the last 5 minutes"

      # Slow response time
      - alert: SlowResponseTime
        expr: histogram_quantile(0.95, rate(django_http_requests_latency_seconds_bucket[5m])) > 2
        for: 10m
        labels:
          severity: warning
          service: reanalytics-backend
        annotations:
          summary: "95th percentile response time exceeds 2 seconds"
          description: "P95 response time is {{ $value | humanize }}s"

      # Database connection pool exhaustion
      - alert: DatabasePoolExhausted
        expr: django_db_connections_total >= 18
        for: 5m
        labels:
          severity: critical
          service: database
        annotations:
          summary: "Database connection pool near limit"
          description: "Active connections: {{ $value }}, limit is 20"

      # Celery workers down
      - alert: CeleryWorkersDown
        expr: celery_workers_total == 0
        for: 2m
        labels:
          severity: critical
          service: celery
        annotations:
          summary: "No Celery workers available"
          description: "All Celery workers are down or unavailable"

      # High Celery task failure rate
      - alert: HighCeleryFailureRate
        expr: rate(celery_task_failed_total[5m]) / rate(celery_task_sent_total[5m]) > 0.1
        for: 10m
        labels:
          severity: warning
          service: celery
        annotations:
          summary: "High Celery task failure rate"
          description: "{{ $value | humanizePercentage }} of tasks are failing"

      # Disk space low
      - alert: DiskSpaceLow
        expr: (node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"}) < 0.1
        for: 5m
        labels:
          severity: warning
          service: infrastructure
        annotations:
          summary: "Disk space below 10%"
          description: "Only {{ $value | humanizePercentage }} disk space remaining"

      # Disk space critical
      - alert: DiskSpaceCritical
        expr: (node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"}) < 0.05
        for: 2m
        labels:
          severity: critical
          service: infrastructure
        annotations:
          summary: "Disk space below 5%"
          description: "Only {{ $value | humanizePercentage }} disk space remaining - URGENT"

      # High memory usage
      - alert: HighMemoryUsage
        expr: (node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes) / node_memory_MemTotal_bytes > 0.9
        for: 10m
        labels:
          severity: critical
          service: infrastructure
        annotations:
          summary: "Memory usage above 90%"
          description: "Memory usage is {{ $value | humanizePercentage }}"

      # Service down
      - alert: ServiceDown
        expr: up == 0
        for: 2m
        labels:
          severity: critical
          service: reanalytics-backend
        annotations:
          summary: "Service {{ $labels.job }} is down"
          description: "{{ $labels.instance }} has been down for more than 2 minutes"

      # Database down
      - alert: DatabaseDown
        expr: up{job="postgresql"} == 0
        for: 1m
        labels:
          severity: critical
          service: database
        annotations:
          summary: "PostgreSQL database is down"
          description: "Database has been unreachable for more than 1 minute"

      # Redis down
      - alert: RedisDown
        expr: up{job="redis"} == 0
        for: 1m
        labels:
          severity: critical
          service: redis
        annotations:
          summary: "Redis is down"
          description: "Redis has been unreachable for more than 1 minute"
```

### Alertmanager Configuration

Install Alertmanager:

```bash
cd /tmp
wget https://github.com/prometheus/alertmanager/releases/latest/download/alertmanager-*.linux-amd64.tar.gz
tar xvfz alertmanager-*.linux-amd64.tar.gz
sudo mv alertmanager-*/alertmanager /usr/local/bin/
sudo mkdir -p /etc/alertmanager /var/lib/alertmanager
```

Create `/etc/alertmanager/alertmanager.yml`:

```yaml
global:
  resolve_timeout: 5m
  smtp_smarthost: 'smtp.gmail.com:587'
  smtp_from: 'alerts@yourdomain.com'
  smtp_auth_username: 'alerts@yourdomain.com'
  smtp_auth_password: 'your-app-password'

route:
  group_by: ['alertname', 'service']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 12h
  receiver: 'team-emails'

  routes:
    # Critical alerts go to PagerDuty
    - match:
        severity: critical
      receiver: 'team-pagerduty'
      continue: true

    # Warning alerts go to Slack
    - match:
        severity: warning
      receiver: 'team-slack'

receivers:
  # Email notifications
  - name: 'team-emails'
    email_configs:
      - to: 'devops@yourdomain.com'
        headers:
          Subject: 'ReAnalytics Alert: {{ .GroupLabels.alertname }}'

  # Slack notifications
  - name: 'team-slack'
    slack_configs:
      - api_url: 'https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK'
        channel: '#alerts'
        title: 'ReAnalytics Alert - {{ .GroupLabels.alertname }}'
        text: '{{ range .Alerts }}{{ .Annotations.summary }}\n{{ .Annotations.description }}{{ end }}'
        send_resolved: true

  # PagerDuty for critical alerts
  - name: 'team-pagerduty'
    pagerduty_configs:
      - service_key: 'YOUR_PAGERDUTY_INTEGRATION_KEY'
        description: '{{ .GroupLabels.alertname }}: {{ .Annotations.summary }}'

inhibit_rules:
  # Inhibit warning if critical is firing
  - source_match:
      severity: 'critical'
    target_match:
      severity: 'warning'
    equal: ['alertname', 'service']
```

Start Alertmanager:

```bash
sudo systemctl start alertmanager
sudo systemctl enable alertmanager
```

---

## Health Checks

### Available Endpoints

The ReAnalytics backend provides three health check endpoints:

#### 1. Comprehensive Health Check

**Endpoint:** `GET /api/v1/core/health/`

**Purpose:** Detailed health status of all system components

**Response (200 OK):**
```json
{
  "status": "healthy",
  "timestamp": "2025-01-21T10:30:00Z",
  "checks": {
    "database": {
      "status": "healthy",
      "message": "Database connection successful"
    },
    "redis": {
      "status": "healthy",
      "message": "Redis connection successful"
    },
    "celery_workers": {
      "status": "healthy",
      "active_workers": 4
    },
    "celery_beat": {
      "status": "healthy",
      "scheduled_tasks": 5
    },
    "disk_space": {
      "status": "healthy",
      "free_gb": 15.5,
      "total_gb": 20.0,
      "percent_free": 77.5
    },
    "memory": {
      "status": "healthy",
      "percent_used": 65.2,
      "available_gb": 1.2
    }
  }
}
```

**Response (503 Service Unavailable):**
```json
{
  "status": "unhealthy",
  "timestamp": "2025-01-21T10:30:00Z",
  "checks": {
    "database": {
      "status": "unhealthy",
      "error": "could not connect to server"
    },
    ...
  }
}
```

#### 2. Readiness Check

**Endpoint:** `GET /api/v1/core/ready/`

**Purpose:** Quick check if application is ready to serve traffic (for load balancers)

**Response (200 OK):**
```json
{
  "status": "ready"
}
```

**Response (503 Service Unavailable):**
```json
{
  "status": "not_ready",
  "error": "Database connection failed"
}
```

#### 3. Liveness Check

**Endpoint:** `GET /api/v1/core/live/`

**Purpose:** Verify application process is alive (for Kubernetes)

**Response (200 OK):**
```json
{
  "status": "alive",
  "timestamp": "2025-01-21T10:30:00Z"
}
```

### Monitoring Health Checks

**Manual Check:**
```bash
curl https://yourdomain.com/api/v1/core/health/
```

**Automated Monitoring (Cron):**
```bash
# Add to crontab: crontab -e
*/5 * * * * curl -f https://yourdomain.com/api/v1/core/health/ || echo "Health check failed" | mail -s "Alert: API Down" devops@yourdomain.com
```

**UptimeRobot Setup:**
1. Create account at https://uptimerobot.com
2. Add HTTP(S) monitor
3. URL: `https://yourdomain.com/api/v1/core/ready/`
4. Interval: 5 minutes
5. Alert contacts: Email, SMS, Slack

**Load Balancer Configuration:**
```nginx
# In Nginx upstream block
upstream reanalytics_backend {
    server 127.0.0.1:8000;

    # Health check
    check interval=3000 rise=2 fall=3 timeout=1000 type=http;
    check_http_send "GET /api/v1/core/ready/ HTTP/1.0\r\n\r\n";
    check_http_expect_alive http_2xx;
}
```

**Kubernetes Probes:**
```yaml
apiVersion: v1
kind: Pod
metadata:
  name: reanalytics-backend
spec:
  containers:
  - name: web
    image: reanalytics-backend:latest
    livenessProbe:
      httpGet:
        path: /api/v1/core/live/
        port: 8000
      initialDelaySeconds: 30
      periodSeconds: 10
    readinessProbe:
      httpGet:
        path: /api/v1/core/ready/
        port: 8000
      initialDelaySeconds: 10
      periodSeconds: 5
```

---

## Database Monitoring

### Connection Pool Status

```bash
# Using Django management command
python manage.py check_db_connections
```

Output:
```
Database Connection Status:
  Total Connections: 12
  Active: 3
  Idle: 9
  Idle in Transaction: 0
  PostgreSQL Max Connections: 100
  Connection Pool Usage: 12.0%

Long-running queries (>10 seconds):
  (No long-running queries detected)

Django Connection Pool Settings:
  CONN_MAX_AGE: 600 seconds
  CONN_HEALTH_CHECKS: True
  ATOMIC_REQUESTS: True
```

### PostgreSQL Statistics Queries

**Active Connections:**
```sql
SELECT count(*) FROM pg_stat_activity;
```

**Long-Running Queries:**
```sql
SELECT
    pid,
    now() - query_start as duration,
    state,
    query
FROM pg_stat_activity
WHERE state = 'active'
  AND now() - query_start > interval '10 seconds'
  AND query NOT LIKE '%pg_stat_activity%'
ORDER BY duration DESC;
```

**Database Size:**
```sql
SELECT
    pg_size_pretty(pg_database_size('reanalytics_db')) as size;
```

**Table Sizes:**
```sql
SELECT
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC
LIMIT 10;
```

**Index Usage:**
```sql
SELECT
    schemaname,
    tablename,
    indexname,
    idx_scan as scans
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
ORDER BY idx_scan ASC
LIMIT 10;
```

**Unused Indexes (candidates for removal):**
```sql
SELECT
    schemaname,
    tablename,
    indexname,
    pg_size_pretty(pg_relation_size(indexrelid)) as size
FROM pg_stat_user_indexes
WHERE idx_scan = 0
  AND schemaname = 'public'
ORDER BY pg_relation_size(indexrelid) DESC;
```

**Cache Hit Ratio (should be >99%):**
```sql
SELECT
    sum(heap_blks_hit) / (sum(heap_blks_hit) + sum(heap_blks_read)) * 100 AS cache_hit_ratio
FROM pg_statio_user_tables;
```

**Blocked Queries:**
```sql
SELECT
    blocked_locks.pid AS blocked_pid,
    blocked_activity.usename AS blocked_user,
    blocking_locks.pid AS blocking_pid,
    blocking_activity.usename AS blocking_user,
    blocked_activity.query AS blocked_statement
FROM pg_catalog.pg_locks blocked_locks
JOIN pg_catalog.pg_stat_activity blocked_activity ON blocked_activity.pid = blocked_locks.pid
JOIN pg_catalog.pg_locks blocking_locks
    ON blocking_locks.locktype = blocked_locks.locktype
    AND blocking_locks.database IS NOT DISTINCT FROM blocked_locks.database
    AND blocking_locks.relation IS NOT DISTINCT FROM blocked_locks.relation
    AND blocking_locks.pid != blocked_locks.pid
JOIN pg_catalog.pg_stat_activity blocking_activity ON blocking_activity.pid = blocking_locks.pid
WHERE NOT blocked_locks.granted;
```

### pgBadger (Log Analysis)

Install pgBadger:
```bash
sudo apt-get install pgbadger
```

Analyze PostgreSQL logs:
```bash
# Generate report
pgbadger /var/log/postgresql/postgresql-15-main.log -o /var/www/html/pgbadger.html

# View report
# Open in browser: http://your-server/pgbadger.html
```

---

## Performance Monitoring

### Django Debug Toolbar (Staging Only)

**WARNING:** Never enable in production!

```python
# settings.py (staging only)
if DEBUG or ENVIRONMENT == 'staging':
    INSTALLED_APPS += ['debug_toolbar']
    MIDDLEWARE.insert(0, 'debug_toolbar.middleware.DebugToolbarMiddleware')
    INTERNAL_IPS = ['127.0.0.1', '10.0.0.0/8']
```

Features:
- SQL query count and timing
- Template rendering time
- Cache hits/misses
- Signal receivers
- Request/response headers

### Query Count Monitoring

```python
# In Django views or management commands
from django.db import connection
from django.test.utils import override_settings

@override_settings(DEBUG=True)
def analyze_queries():
    # Your code here
    print(f"Total queries: {len(connection.queries)}")
    for query in connection.queries:
        print(f"Time: {query['time']}s - {query['sql'][:100]}")
```

### Slow Query Logging

Enable in `settings.py`:

```python
LOGGING['loggers']['django.db.backends'] = {
    'level': 'DEBUG',
    'handlers': ['console', 'file'],
    'propagate': False,
}
```

Or temporarily in PostgreSQL:

```sql
-- Enable slow query logging (queries >1s)
ALTER SYSTEM SET log_min_duration_statement = 1000;
SELECT pg_reload_conf();

-- View slow queries in logs
-- tail -f /var/log/postgresql/postgresql-15-main.log | grep "duration:"
```

### Load Testing

Using Locust:

```bash
# Install Locust
pip install locust

# Create locustfile.py
cat > locustfile.py << 'EOF'
from locust import HttpUser, task, between

class ReAnalyticsUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        # Login
        response = self.client.post("/api/v1/auth/login/", json={
            "email": "test@example.com",
            "password": "testpass"
        })
        self.token = response.json()["access"]

    @task(3)
    def view_dashboard(self):
        self.client.get("/api/v1/agents/me/", headers={
            "Authorization": f"Bearer {self.token}"
        })

    @task(1)
    def view_customers(self):
        self.client.get("/api/v1/customers/", headers={
            "Authorization": f"Bearer {self.token}"
        })
EOF

# Run load test
locust -f locustfile.py --host=https://yourdomain.com
# Open browser: http://localhost:8089
```

---

## Security Monitoring

### Failed Login Attempts

Check Redis for blocked IPs:

```bash
# View blocked IPs
redis-cli KEYS "blocked_ip:*"

# View login attempts for specific IP
redis-cli GET "login_attempts:192.168.1.100"

# Unblock IP (if legitimate)
python manage.py unblock_ip 192.168.1.100
```

### Audit Logs

```python
# Django shell
from apps.core.models import AuditLog

# Recent failed logins
AuditLog.objects.filter(
    action='login',
    success=False
).order_by('-timestamp')[:100]

# Suspicious activity
AuditLog.objects.filter(
    severity='high'
).order_by('-timestamp')[:50]

# User activity
AuditLog.objects.filter(
    user_id=123
).order_by('-timestamp')[:20]
```

### Security Scans

```bash
# Check for security issues
python manage.py check --deploy

# Check for outdated packages
pip list --outdated

# Check for known vulnerabilities
pip install pip-audit
pip-audit

# Scan with Bandit
pip install bandit
bandit -r apps/
```

---

## Backup Monitoring

### Check Last Backup

```bash
# List recent backups
ls -lht /backups/postgresql/ | head -10

# Check backup size
du -h /backups/postgresql/backup-$(date +%Y%m%d)*.dump
```

### Verify Backup Integrity

```bash
# List contents without restoring
pg_restore --list /backups/postgresql/backup-2025-01-21.dump | head -20

# Test restore to temporary database
createdb reanalytics_test
pg_restore -d reanalytics_test /backups/postgresql/backup-2025-01-21.dump
psql -d reanalytics_test -c "SELECT count(*) FROM users_user;"
dropdb reanalytics_test
```

### Automated Backup Monitoring

Add to crontab:

```bash
#!/bin/bash
# /usr/local/bin/check-backup.sh

BACKUP_DIR="/backups/postgresql"
YESTERDAY=$(date -d "yesterday" +%Y%m%d)
BACKUP_FILE="$BACKUP_DIR/backup-$YESTERDAY.dump"

if [ ! -f "$BACKUP_FILE" ]; then
    echo "ERROR: Backup file not found: $BACKUP_FILE" | mail -s "Backup Alert" devops@yourdomain.com
    exit 1
fi

# Check if backup is older than 25 hours
BACKUP_AGE=$(find "$BACKUP_FILE" -mmin +1500)
if [ -n "$BACKUP_AGE" ]; then
    echo "ERROR: Backup file is too old: $BACKUP_FILE" | mail -s "Backup Alert" devops@yourdomain.com
    exit 1
fi

echo "Backup check passed: $BACKUP_FILE"
```

Add to crontab:
```bash
0 8 * * * /usr/local/bin/check-backup.sh
```

---

## Incident Response

### Severity Levels

**P0 - Critical:**
- Complete service outage
- Data loss
- Security breach
- Response Time: Immediate (within 15 minutes)
- Examples:
  - Database down
  - All API endpoints returning 500
  - Payment processing completely broken
  - Data breach detected

**P1 - High:**
- Major feature broken
- Significant user impact
- Response Time: Within 1 hour
- Examples:
  - Payment processing intermittently failing
  - Login broken for some users
  - Commission calculations incorrect

**P2 - Medium:**
- Minor feature broken
- Some users affected
- Response Time: Within 4 hours
- Examples:
  - Email delivery delayed
  - Admin UI issue
  - Report generation slow

**P3 - Low:**
- Cosmetic issue
- No functional impact
- Response Time: Next business day
- Examples:
  - Styling issue
  - Typo in email template
  - Non-critical warning in logs

### Incident Response Procedure

1. **Detect:** Alert received (Sentry, Prometheus, manual report)
2. **Acknowledge:** Respond to alert within SLA
3. **Assess:** Determine severity and impact
4. **Communicate:**
   - Internal: Notify team via Slack
   - External: Update status page (if applicable)
5. **Investigate:** Check logs, metrics, health checks
6. **Mitigate:** Implement immediate fix or workaround
7. **Resolve:** Apply permanent fix
8. **Verify:** Confirm issue is resolved
9. **Document:** Write incident report
10. **Review:** Post-incident analysis meeting

### Incident Command

**Incident Commander:** First on-call engineer to respond
**Communications Lead:** Updates stakeholders
**Technical Lead:** Coordinates technical investigation

### War Room

For P0/P1 incidents, create Slack channel: `#incident-YYYY-MM-DD`

---

## Useful Commands Reference

### Application Management

```bash
# Docker
docker-compose -f docker-compose.prod.yml ps
docker-compose -f docker-compose.prod.yml logs -f web
docker-compose -f docker-compose.prod.yml restart web
docker-compose -f docker-compose.prod.yml exec web python manage.py shell

# Supervisor
sudo supervisorctl status
sudo supervisorctl restart all
sudo supervisorctl tail -f reanalytics-gunicorn
sudo supervisorctl stop reanalytics-celery-worker
```

### Database

```bash
# Connect
psql -h localhost -U reanalytics -d reanalytics_db

# Django commands
python manage.py dbshell
python manage.py check_db_connections
python manage.py migrate --plan

# Backup
pg_dump -h localhost -U reanalytics -Fc reanalytics_db > backup.dump

# Restore
pg_restore -h localhost -U reanalytics -d reanalytics_db -c backup.dump
```

### Cache

```bash
# Clear Django cache
python manage.py shell -c "from django.core.cache import cache; cache.clear()"

# Redis CLI
redis-cli
> INFO stats
> KEYS *
> FLUSHDB
```

### Logs

```bash
# View logs
sudo tail -f /var/log/reanalytics/*.log
sudo journalctl -u nginx -f

# Search logs
sudo grep -i "error" /var/log/reanalytics/*.log
sudo grep "500" /var/log/nginx/access.log | tail -20
```

### System Monitoring

```bash
# Resource usage
top
htop
free -h
df -h

# Network
netstat -tulpn
ss -tulpn
```

---

## Dashboard Access

- **Grafana:** http://monitoring.yourdomain.com:3000
- **Prometheus:** http://monitoring.yourdomain.com:9090
- **Sentry:** https://sentry.io/organizations/your-org
- **Admin Panel:** https://yourdomain.com/admin/
- **API Docs:** https://yourdomain.com/api/docs/

---

## Support

For monitoring issues, contact:
- **Email:** devops@yourdomain.com
- **Slack:** #devops
- **On-Call:** See PagerDuty schedule

---

**Last Updated:** 2025-01-21
**Maintained By:** ReAnalytics DevOps Team
