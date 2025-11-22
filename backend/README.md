# Re

Analytics & Consulting - Django Backend

## Project Overview

This is the Django backend for ReAnalytics & Consulting, a comprehensive IT business platform with multi-level referral system, subscription management, and extensive reporting.

## Setup Status

### COMPLETED

1. **Project Structure**
   - Django project initialized with config module
   - 14 apps created and configured
   - Docker and Docker Compose configuration ready

2. **Requirements**
   - Complete requirements.txt with all necessary packages
   - Dockerfile for production deployment
   - .dockerignore configured

3. **Configuration**
   - Django settings with environment variable support
   - Database (PostgreSQL) configuration
   - Redis and Celery configuration
   - JWT authentication setup
   - CORS configuration
   - API documentation (drf-spectacular) setup
   - Email configuration (Brevo/Sendinblue)
   - Stripe and PayPal integration ready
   - QuickBooks integration prepared
   - Sentry error tracking configured

4. **Models Created**
   - Users: Custom User model with email authentication, Role, UserRole
   - Geography: Country, Region (hierarchical)
   - Schools: School, SchoolFaculty, Specialization
   - Agents: Agent, AgentRelationship
   - Products: ProductCategory, Product, ProductPrice (SCD Type 2)
   - Customers: Customer, CustomerLocation, CustomerSatisfaction
   - **Transactions: Transaction (WITH transaction-based commission rates)** - CRITICAL MODEL

### REMAINING TASKS

1. **Complete Models** (apps/*/models.py):
   - Subscriptions: Subscription model
   - Commissions: CommissionConfigGlobal, CommissionConfigAgent, Commission, CommissionPayment, CommissionPaymentItem
   - Referrals: ReferralClick
   - Testimonials: Testimonial
   - Reports: FactAgentPerformanceDaily, DimDate
   - QuickBooks: QuickBooksConnection, QuickBooksSyncLog
   - Core: SystemBranding, SystemConfig, EmailTemplate

2. **Create URL Patterns** (apps/*/urls.py):
   - URL patterns for all 14 apps
   - API versioning (/api/v1/)

3. **Create Serializers** (apps/*/serializers.py):
   - DRF serializers for all models
   - Nested serializers where needed

4. **Create Views** (apps/*/views.py):
   - ViewSets for all models
   - Custom actions for business logic
   - Permission classes

5. **Create Admin** (apps/*/admin.py):
   - ModelAdmin for all models
   - Custom admin actions
   - Inline editing where appropriate

6. **Management Commands**:
   - apps/core/management/commands/seed_branding.py
   - apps/core/management/commands/seed_commission_config.py
   - apps/core/management/commands/seed_roles.py

7. **Celery Tasks** (apps/*/tasks.py):
   - Subscription renewal processing
   - Commission payment processing
   - Dunning management
   - QuickBooks synchronization
   - Analytics updates
   - Email notifications

8. **Tests** (apps/*/tests.py):
   - Unit tests for models
   - API endpoint tests
   - Integration tests

9. **Run Migrations**:
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

10. **Create Superuser**:
    ```bash
    python manage.py createsuperuser
    ```

## Quick Start

### Using Docker Compose (Recommended)

```bash
# From project root
cd /mnt/d/scripts_path/reanalytics

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f backend

# Run migrations
docker-compose exec backend python manage.py makemigrations
docker-compose exec backend python manage.py migrate

# Create superuser
docker-compose exec backend python manage.py createsuperuser

# Seed initial data
docker-compose exec backend python manage.py seed_branding
docker-compose exec backend python manage.py seed_commission_config
docker-compose exec backend python manage.py seed_roles

# Access services:
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/api/docs/
# Admin Panel: http://localhost:8000/admin/
# Flower (Celery): http://localhost:5555
```

### Local Development

```bash
# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp ../.env.example ../.env
# Edit .env with your configuration

# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Run development server
python manage.py runserver
```

## Project Structure

```
backend/
├── config/                  # Django project settings
│   ├── __init__.py
│   ├── settings.py         # Main settings file
│   ├── urls.py             # Root URL configuration
│   ├── wsgi.py
│   ├── asgi.py
│   └── celery.py           # Celery configuration
├── apps/                   # Django applications
│   ├── users/              # User management & authentication
│   ├── agents/             # Agent/referral system
│   ├── customers/          # Customer management
│   ├── schools/            # Schools, faculties, specializations
│   ├── geography/          # Countries, regions
│   ├── products/           # Products, courses, services
│   ├── subscriptions/      # Subscription management
│   ├── transactions/       # Transaction tracking (WITH commission rates)
│   ├── commissions/        # Commission calculations & payments
│   ├── referrals/          # Referral click tracking
│   ├── testimonials/       # Customer testimonials
│   ├── reports/            # Reporting & analytics
│   ├── quickbooks/         # QuickBooks integration
│   └── core/               # Core utilities & system configuration
├── manage.py
├── requirements.txt
├── Dockerfile
└── README.md               # This file
```

## Key Features

### 1. Transaction-Based Commission Rates (IMPLEMENTED)

The Transaction model includes commission rates that are populated when the transaction is created:

```python
class Transaction(models.Model):
    # ... other fields ...

    # CRITICAL: Transaction-based commission rates
    commission_level_1_rate = models.DecimalField(max_digits=10, decimal_places=4, default=10.0000)
    commission_level_2_rate = models.DecimalField(max_digits=10, decimal_places=4, default=5.0000)
    commission_level_3_rate = models.DecimalField(max_digits=10, decimal_places=4, default=2.0000)
    commission_level_4_rate = models.DecimalField(max_digits=10, decimal_places=4, null=True)
    commission_level_5_rate = models.DecimalField(max_digits=10, decimal_places=4, null=True)

    commission_config_source = models.CharField(max_length=50)
    commission_config_snapshot = models.JSONField(null=True)

    def populate_commission_rates(self):
        """Populate commission rates from agent or global config"""
        # Implementation in model

    def calculate_commissions(self):
        """Calculate commissions using transaction's stored rates"""
        # Implementation in model
```

### 2. Custom User Model
- Email-based authentication
- UUID primary keys
- Role-based access control
- JWT token authentication

### 3. Multi-Level Referral System
- Agent profiles with unique referral links
- Hierarchical agent relationships
- Referral click tracking
- Multi-level commission structure

### 4. Comprehensive Customer Management
- Customers separate from users
- Geographic tracking (Country → Region 1 → Region 2)
- School hierarchy (School → Faculty → Specialization)
- Customer satisfaction tracking

### 5. Product Catalog
- Multiple product types (courses, services, certifications)
- SCD Type 2 pricing for historical accuracy
- Category hierarchy

### 6. Subscription Management (TO BE IMPLEMENTED)
- Multiple billing periods
- Trial periods
- Pause/resume functionality
- Automatic renewals

### 7. Commission System (TO BE IMPLEMENTED)
- Global commission configuration (SCD Type 2)
- Agent-specific configuration (SCD Type 2)
- Transaction-based rate population
- Automated commission calculations
- Payment processing

### 8. QuickBooks Integration (TO BE IMPLEMENTED)
- Customer sync
- Invoice sync
- Payment sync
- Commission payout sync (as expenses)

## API Documentation

Once the server is running, API documentation is available at:

- **Swagger UI**: http://localhost:8000/api/docs/
- **ReDoc**: http://localhost:8000/api/redoc/
- **Schema**: http://localhost:8000/api/schema/

## Environment Variables

Required environment variables (see .env.example):

```bash
# Django
SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DATABASE_URL=postgresql://user:password@host:port/database

# Redis & Celery
REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/0

# Stripe
STRIPE_PUBLIC_KEY=pk_test_...
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...

# PayPal
PAYPAL_CLIENT_ID=...
PAYPAL_CLIENT_SECRET=...

# Email (Brevo)
BREVO_API_KEY=...
DEFAULT_FROM_EMAIL=noreply@reanalytics.com

# QuickBooks
QUICKBOOKS_CLIENT_ID=...
QUICKBOOKS_CLIENT_SECRET=...

# Sentry (optional)
SENTRY_DSN=...
```

## Default Configuration

### Company Information
- Company: ReAnalytics & Consulting
- Short Name: ReAnalytics

### Commission Defaults
- Level 1: 10%
- Level 2: 5%
- Level 3: 2%
- Minimum Payout: $10
- Payment Frequency: Weekly

### Branding Defaults
- Primary Color: #3b4cca (Blue)
- Secondary Color: #f9ed32 (Yellow)
- Accent Color 1: #ff1f8f (Pink)
- Accent Color 2: #00d084 (Green)
- Theme: Light

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=apps --cov-report=html

# Run specific app tests
pytest apps/users/tests.py

# Run in Docker
docker-compose exec backend pytest
```

## Production Deployment

1. Set `DEBUG=False` in environment
2. Configure proper `SECRET_KEY`
3. Set up SSL certificates
4. Configure static file serving (Nginx/Cloudflare)
5. Set up database backups
6. Configure monitoring (Sentry)
7. Set up log aggregation
8. Configure CDN for media files

## Support

For issues or questions, contact the development team or refer to:
- Technical Specification: /mnt/d/scripts_path/reanalytics/TECHNICAL_SPECIFICATION.md
- Database Schema: /mnt/d/scripts_path/reanalytics/DATABASE_SCHEMA_UPDATED.md

## License

Proprietary - ReAnalytics & Consulting
