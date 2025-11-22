# Quick Start Guide - ReAnalytics Backend

## Prerequisites

- Python 3.12+
- PostgreSQL 13+ running
- Redis server running
- Virtual environment already created (.venv)

## Step 1: Activate Virtual Environment

```bash
cd /mnt/d/scripts_path/reanalytics/backend
source .venv/bin/activate  # Note: No ../ prefix
```

## Step 2: Install/Update Dependencies

```bash
pip install -r requirements.txt
```

## Step 3: Set Up Environment Variables

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your settings
nano .env  # or vim .env
```

**Minimum required settings for local development:**

```bash
# Django Settings
DEBUG=True
SECRET_KEY=your-secret-key-at-least-50-characters-long-generate-random
ALLOWED_HOSTS=localhost,127.0.0.1

# Database (PostgreSQL)
DB_NAME=reanalytics
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_HOST=localhost
DB_PORT=5432

# Redis
REDIS_URL=redis://localhost:6379/0

# Required for development
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8000
```

## Step 4: Run Database Migrations

```bash
python manage.py migrate
```

## Step 5: Create Superuser (Optional but Recommended)

```bash
python manage.py createsuperuser
```

## Step 6: Start the Development Server

### Option A: Django Development Server (Simple)

```bash
python manage.py runserver 8000
```

The backend will be available at: http://localhost:8000

### Option B: Gunicorn (Production-like)

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 4
```

## Step 7: Start Celery Workers (Optional - for background tasks)

In a new terminal:

```bash
cd /mnt/d/scripts_path/reanalytics/backend
source .venv/bin/activate
celery -A config worker -l info
```

## Step 8: Start Celery Beat (Optional - for scheduled tasks)

In another new terminal:

```bash
cd /mnt/d/scripts_path/reanalytics/backend
source .venv/bin/activate
celery -A config beat -l info
```

---

## Testing the Backend

### 1. Health Check Endpoints

Test all health check endpoints:

```bash
# Liveness check (basic)
curl http://localhost:8000/api/v1/core/live/

# Readiness check (with DB/cache)
curl http://localhost:8000/api/v1/core/ready/

# Comprehensive health check
curl http://localhost:8000/api/v1/core/health/
```

Expected responses should show `"status": "alive"` or `"status": "healthy"`.

### 2. API Documentation

Access the interactive API documentation:

- **Swagger UI**: http://localhost:8000/api/docs/
- **ReDoc**: http://localhost:8000/api/redoc/
- **Admin Panel**: http://localhost:8000/admin/

### 3. Run Validation Script

```bash
python validate_backend.py
```

This runs comprehensive backend validation without needing a database connection.

### 4. Run Django System Checks

```bash
# Basic system check
python manage.py check

# Production deployment check
python manage.py check --deploy
```

### 5. Run Database Connection Test

```bash
python manage.py check_db_connections
```

This shows active PostgreSQL connections and pool status.

### 6. Test API Endpoints

#### Get System Branding (Public)
```bash
curl http://localhost:8000/api/v1/core/branding/public/
```

#### Get Commission Rates (Public)
```bash
curl http://localhost:8000/api/v1/core/config/commission-rates/
```

#### Register a User
```bash
curl -X POST http://localhost:8000/api/v1/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "SecurePassword123!",
    "password_confirm": "SecurePassword123!",
    "first_name": "Test",
    "last_name": "User"
  }'
```

#### Login
```bash
curl -X POST http://localhost:8000/api/v1/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "SecurePassword123!"
  }'
```

---

## Common Issues & Solutions

### Issue: "No module named 'config'"
**Solution**: Make sure you're in the correct directory and virtual environment is activated.

### Issue: "Connection to database failed"
**Solution**:
1. Start PostgreSQL: `sudo service postgresql start`
2. Check credentials in `.env` file
3. Create database: `createdb reanalytics`

### Issue: "Redis connection failed"
**Solution**: Start Redis server: `sudo service redis-server start`

### Issue: "ImportError: cannot import name 'X'"
**Solution**: Reinstall dependencies: `pip install -r requirements.txt --force-reinstall`

### Issue: Port 8000 already in use
**Solution**:
```bash
# Find process using port 8000
lsof -i :8000

# Kill the process
kill -9 <PID>

# Or use a different port
python manage.py runserver 8001
```

---

## Quick Test Script

Create and run this quick test:

```bash
# Save as test_backend.sh
#!/bin/bash

echo "=== Testing Backend ==="

echo "1. Checking liveness..."
curl -s http://localhost:8000/api/v1/core/live/ | python -m json.tool

echo -e "\n2. Checking readiness..."
curl -s http://localhost:8000/api/v1/core/ready/ | python -m json.tool

echo -e "\n3. Checking health..."
curl -s http://localhost:8000/api/v1/core/health/ | python -m json.tool

echo -e "\n4. Getting commission rates..."
curl -s http://localhost:8000/api/v1/core/config/commission-rates/ | python -m json.tool

echo -e "\n=== All tests complete ==="
```

Make it executable and run:
```bash
chmod +x test_backend.sh
./test_backend.sh
```

---

## Development Workflow

1. **Make changes to code**
2. **Restart development server** (Ctrl+C and `python manage.py runserver` again)
3. **Test changes** using curl or Postman
4. **Check logs** in terminal for errors
5. **Run validation**: `python validate_backend.py`

## Monitoring During Development

### Watch Django Logs
The development server shows all requests and errors in real-time.

### Watch Celery Logs
If running Celery, you'll see task execution in the Celery worker terminal.

### Database Queries
Set `DEBUG=True` in .env to see SQL queries in Django logs.

---

## Next Steps

1. **Frontend Integration**: Connect your React/Next.js frontend to http://localhost:8000
2. **Payment Gateway Setup**: Add real Stripe/PayPal keys to .env
3. **Email Configuration**: Configure SMTP settings for email sending
4. **Production Deployment**: Follow DEPLOYMENT_RUNBOOK.md for production setup

## Support

- Deployment Guide: `DEPLOYMENT_RUNBOOK.md`
- Monitoring Guide: `MONITORING_GUIDE.md`
- Validation Script: `python validate_backend.py`
