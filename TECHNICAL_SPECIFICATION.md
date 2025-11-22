# IT Business Platform - Technical Specification
## Multi-Level Referral System with Subscription Management

**Version:** 1.0
**Last Updated:** 2025-11-21
**Project Duration:** 32 weeks
**Architecture:** Django + Next.js + PostgreSQL + Redis

---

## Table of Contents
1. [Architecture Overview](#architecture-overview)
2. [Technology Stack](#technology-stack)
3. [Database Schema](#database-schema)
4. [Commission Rate System](#commission-rate-system)
5. [API Endpoints](#api-endpoints)
6. [Reporting System](#reporting-system)
7. [QuickBooks Integration](#quickbooks-integration)
8. [Docker Setup](#docker-setup)
9. [Development Phases](#development-phases)
10. [Security Considerations](#security-considerations)

---

## 1. Architecture Overview

### System Components

```
┌─────────────────────────────────────────────────────────────┐
│                    CLIENT LAYER                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │   Web App    │  │  Admin Panel │  │  Agent Portal│      │
│  │  (Next.js)   │  │  (Next.js)   │  │  (Next.js)   │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
                         ▼ HTTPS
┌─────────────────────────────────────────────────────────────┐
│                 API GATEWAY (Nginx/Cloudflare)               │
└─────────────────────────────────────────────────────────────┘
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              DJANGO APPLICATION (Gunicorn)                   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Core Services:                                       │   │
│  │  • Auth Service      • User Service                  │   │
│  │  • Agent Service     • Referral Service              │   │
│  │  • Subscription      • Payment Service               │   │
│  │  • Commission        • Reporting Service             │   │
│  │  • QuickBooks API    • Notification Service          │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
         ▼              ▼               ▼              ▼
┌──────────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐
│ PostgreSQL   │  │  Redis   │  │  Celery  │  │ Storage  │
│   Database   │  │  Cache   │  │ Workers  │  │(R2/MinIO)│
└──────────────┘  └──────────┘  └──────────┘  └──────────┘
         ▼
┌─────────────────────────────────────────────────────────────┐
│              EXTERNAL INTEGRATIONS                           │
│  Stripe | PayPal | QuickBooks | Brevo | Certiport (Future) │
└─────────────────────────────────────────────────────────────┘
```

### Design Principles
1. **Configuration over Code**: All business rules stored in database
2. **Transaction Integrity**: Commission rates stored at transaction level
3. **Scalability**: Async processing with Celery for heavy operations
4. **Cost Optimization**: Free/open-source tools prioritized
5. **API-First**: RESTful API for frontend and future integrations

---

## 2. Technology Stack

### Backend Stack (All Free/Open Source)
```python
# Core Framework
django==5.1.3
djangorestframework==3.14.0
django-environ==0.11.2

# Database & ORM
psycopg2-binary==2.9.9
django-model-utils==4.3.1

# Authentication & Security
djangorestframework-simplejwt==5.3.0
django-cors-headers==4.3.1
django-ratelimit==4.1.0
cryptography==41.0.7

# Background Tasks
celery==5.3.4
redis==5.0.1
django-celery-beat==2.5.0
flower==2.0.1

# Payment Processing
stripe==7.8.0
paypalrestsdk==1.13.1

# API Documentation
drf-spectacular==0.27.0

# Data Processing & Analytics
pandas==2.1.4
polars==0.20.3
numpy==1.26.2

# Reporting & Exports
openpyxl==3.1.2  # Excel export
reportlab==4.0.7  # PDF generation
plotly==5.18.0    # Interactive charts

# Email
django-anymail==10.2
# Brevo (Sendinblue) - 300 emails/day FREE

# Testing
pytest==7.4.3
pytest-django==4.7.0
pytest-cov==4.1.0
factory-boy==3.3.0
faker==20.1.0

# Monitoring
sentry-sdk==1.39.2

# QuickBooks Integration
intuitlib==0.3.0
python-quickbooks==0.9.5
```

### Frontend Stack (All Free)
```json
{
  "dependencies": {
    "next": "14.0.4",
    "react": "18.2.0",
    "react-dom": "18.2.0",
    "typescript": "5.3.3",
    "tailwindcss": "3.4.0",
    "@radix-ui/react-*": "latest",
    "recharts": "2.10.3",
    "react-hook-form": "7.49.2",
    "zod": "3.22.4",
    "zustand": "4.4.7",
    "@tanstack/react-query": "5.17.9",
    "axios": "1.6.2",
    "date-fns": "3.0.6",
    "lucide-react": "0.303.0"
  }
}
```

### Infrastructure (Free/Low-Cost)
- **Container Runtime**: Docker + Docker Compose
- **Database**: PostgreSQL 15 (open source)
- **Cache**: Redis 7 (open source)
- **CDN**: Cloudflare (FREE tier)
- **Storage**: Cloudflare R2 (10GB FREE) or MinIO (self-hosted)
- **Email**: Brevo (300 emails/day FREE)
- **Monitoring**: Sentry (5k errors/month FREE)
- **Analytics**: PostHog (self-hosted) or Matomo (self-hosted)
- **Hosting**: Hetzner/Contabo ($5-20/month) or DigitalOcean

---

## 3. Database Schema

### 3.1 User Management

#### users
```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    phone VARCHAR(50),
    avatar_url VARCHAR(500),
    timezone VARCHAR(50) DEFAULT 'UTC',
    language VARCHAR(10) DEFAULT 'en',
    is_active BOOLEAN DEFAULT TRUE,
    is_verified BOOLEAN DEFAULT FALSE,
    email_verified_at TIMESTAMP,
    last_login TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    -- Indexes
    INDEX idx_users_email (email),
    INDEX idx_users_active (is_active)
);
```

#### roles
```sql
CREATE TABLE roles (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL,
    slug VARCHAR(50) UNIQUE NOT NULL,
    description TEXT,
    permissions JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Default roles: customer, agent, admin, super_admin

CREATE TABLE user_roles (
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    role_id INTEGER REFERENCES roles(id) ON DELETE CASCADE,
    assigned_at TIMESTAMP DEFAULT NOW(),
    assigned_by UUID REFERENCES users(id),
    PRIMARY KEY (user_id, role_id)
);
```

### 3.2 Agent System

#### agents
```sql
CREATE TABLE agents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    agent_code VARCHAR(20) UNIQUE NOT NULL,
    status VARCHAR(20) DEFAULT 'pending', -- pending, active, suspended, terminated
    tier_level INTEGER DEFAULT 1,
    referral_link_slug VARCHAR(100) UNIQUE NOT NULL,

    -- Payment Information (encrypted)
    payment_email VARCHAR(255),
    payment_method VARCHAR(50), -- bank_transfer, paypal, stripe
    bank_account_info_encrypted TEXT,
    paypal_email VARCHAR(255),
    stripe_account_id VARCHAR(255),

    -- Tax & Compliance
    tax_id VARCHAR(50),
    tax_country VARCHAR(2),

    -- Verification
    verification_status VARCHAR(20) DEFAULT 'unverified',
    verification_documents JSONB,
    verified_at TIMESTAMP,
    verified_by UUID REFERENCES users(id),

    -- Approval
    approved_by UUID REFERENCES users(id),
    approved_at TIMESTAMP,
    rejection_reason TEXT,

    -- Metadata
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    -- Indexes
    INDEX idx_agents_status (status),
    INDEX idx_agents_code (agent_code),
    INDEX idx_agents_slug (referral_link_slug)
);
```

#### agent_relationships
```sql
CREATE TABLE agent_relationships (
    id SERIAL PRIMARY KEY,
    agent_id UUID REFERENCES agents(id) ON DELETE CASCADE,
    parent_agent_id UUID REFERENCES agents(id) ON DELETE CASCADE,
    level INTEGER NOT NULL, -- 1 = direct, 2 = second level, etc.
    established_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(agent_id, parent_agent_id),

    -- Indexes
    INDEX idx_agent_rel_agent (agent_id),
    INDEX idx_agent_rel_parent (parent_agent_id),
    INDEX idx_agent_rel_level (level)
);
```

### 3.3 Commission Configuration (SCD Type 2)

#### commission_configs_global
```sql
CREATE TABLE commission_configs_global (
    id SERIAL PRIMARY KEY,
    config_name VARCHAR(100) NOT NULL,
    level INTEGER NOT NULL, -- 1, 2, 3, etc.
    commission_type VARCHAR(20) NOT NULL, -- percentage, fixed, tiered
    commission_value DECIMAL(10, 4) NOT NULL, -- e.g., 10.0000 for 10%

    -- Constraints
    min_transaction_amount DECIMAL(10, 2),
    max_commission_amount DECIMAL(10, 2),

    -- Product/Category filters
    applies_to_product_category VARCHAR(100), -- NULL = all products
    applies_to_product_type VARCHAR(50), -- course, service, product, NULL = all

    -- SCD Type 2 fields
    effective_from TIMESTAMP NOT NULL DEFAULT NOW(),
    effective_to TIMESTAMP,
    is_current BOOLEAN DEFAULT TRUE,
    version INTEGER DEFAULT 1,

    -- Audit
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP DEFAULT NOW(),
    change_reason TEXT,

    -- Indexes
    INDEX idx_global_config_current (config_name, level, is_current) WHERE is_current = TRUE,
    INDEX idx_global_config_dates (effective_from, effective_to),
    INDEX idx_global_config_category (applies_to_product_category)
);
```

#### commission_configs_agent
```sql
CREATE TABLE commission_configs_agent (
    id SERIAL PRIMARY KEY,
    agent_id UUID REFERENCES agents(id) ON DELETE CASCADE,
    level INTEGER NOT NULL,
    commission_type VARCHAR(20) NOT NULL,
    commission_value DECIMAL(10, 4) NOT NULL,

    -- Constraints (same as global)
    min_transaction_amount DECIMAL(10, 2),
    max_commission_amount DECIMAL(10, 2),
    applies_to_product_category VARCHAR(100),
    applies_to_product_type VARCHAR(50),

    -- SCD Type 2 fields
    effective_from TIMESTAMP NOT NULL DEFAULT NOW(),
    effective_to TIMESTAMP,
    is_current BOOLEAN DEFAULT TRUE,
    version INTEGER DEFAULT 1,

    -- Audit
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP DEFAULT NOW(),
    change_reason TEXT,

    -- Indexes
    INDEX idx_agent_config_current (agent_id, level, is_current) WHERE is_current = TRUE,
    INDEX idx_agent_config_dates (effective_from, effective_to)
);
```

### 3.4 Products & Subscriptions

#### product_categories
```sql
CREATE TABLE product_categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    description TEXT,
    parent_category_id INTEGER REFERENCES product_categories(id),
    sort_order INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    INDEX idx_category_slug (slug),
    INDEX idx_category_parent (parent_category_id)
);
```

#### products
```sql
CREATE TABLE products (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    category_id INTEGER REFERENCES product_categories(id),
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(255) UNIQUE NOT NULL,
    description TEXT,
    long_description TEXT,
    product_type VARCHAR(50) NOT NULL, -- course, service, product, certification
    status VARCHAR(20) DEFAULT 'draft', -- draft, active, archived

    -- Course-specific
    curriculum JSONB, -- Course structure
    duration_days INTEGER, -- Expected completion time
    difficulty_level VARCHAR(20), -- beginner, intermediate, advanced

    -- Certification-specific (Future Certiport)
    certification_provider VARCHAR(100), -- certiport, pearson, etc.
    certification_code VARCHAR(100),
    exam_duration_minutes INTEGER,

    -- Media
    thumbnail_url VARCHAR(500),
    preview_video_url VARCHAR(500),

    -- SEO
    meta_title VARCHAR(255),
    meta_description TEXT,

    -- Metadata
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    INDEX idx_products_slug (slug),
    INDEX idx_products_type (product_type),
    INDEX idx_products_status (status),
    INDEX idx_products_category (category_id)
);
```

#### product_prices (SCD Type 2)
```sql
CREATE TABLE product_prices (
    id SERIAL PRIMARY KEY,
    product_id UUID REFERENCES products(id) ON DELETE CASCADE,

    -- Price type
    price_type VARCHAR(50) NOT NULL, -- one_time, monthly, quarterly, annual, custom
    billing_interval_days INTEGER, -- NULL for one_time, custom value for custom

    -- Pricing
    currency VARCHAR(3) DEFAULT 'USD',
    amount DECIMAL(10, 2) NOT NULL,
    setup_fee DECIMAL(10, 2) DEFAULT 0,

    -- Trial
    trial_days INTEGER DEFAULT 0,
    trial_amount DECIMAL(10, 2) DEFAULT 0, -- 0 = free trial

    -- SCD Type 2
    effective_from TIMESTAMP NOT NULL DEFAULT NOW(),
    effective_to TIMESTAMP,
    is_current BOOLEAN DEFAULT TRUE,
    version INTEGER DEFAULT 1,

    created_at TIMESTAMP DEFAULT NOW(),

    INDEX idx_product_prices_current (product_id, is_current) WHERE is_current = TRUE,
    INDEX idx_product_prices_dates (effective_from, effective_to)
);
```

#### subscriptions
```sql
CREATE TABLE subscriptions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    product_id UUID REFERENCES products(id),
    price_id INTEGER REFERENCES product_prices(id),

    -- Status
    status VARCHAR(20) NOT NULL, -- active, paused, cancelled, expired, trial, past_due

    -- Billing periods
    current_period_start TIMESTAMP NOT NULL,
    current_period_end TIMESTAMP NOT NULL,
    billing_cycle_day INTEGER, -- Day of month for billing

    -- Trial
    trial_start TIMESTAMP,
    trial_end TIMESTAMP,

    -- Cancellation
    cancel_at_period_end BOOLEAN DEFAULT FALSE,
    cancelled_at TIMESTAMP,
    cancellation_reason TEXT,
    cancellation_feedback TEXT,

    -- Pause
    pause_collection JSONB, -- {paused_at, resume_at, reason}

    -- Payment
    payment_method_id VARCHAR(255),
    next_payment_attempt TIMESTAMP,
    failed_payment_count INTEGER DEFAULT 0,

    -- Gateway IDs
    stripe_subscription_id VARCHAR(255) UNIQUE,
    paypal_subscription_id VARCHAR(255) UNIQUE,

    -- Metadata
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    INDEX idx_sub_user (user_id),
    INDEX idx_sub_status (status),
    INDEX idx_sub_period_end (current_period_end),
    INDEX idx_sub_next_payment (next_payment_attempt)
);
```

### 3.5 Transactions (CRITICAL - Transaction-Based Commission Rates)

#### transactions
```sql
CREATE TABLE transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transaction_number VARCHAR(50) UNIQUE NOT NULL,

    -- Core Information
    user_id UUID REFERENCES users(id),
    subscription_id UUID REFERENCES subscriptions(id),
    product_id UUID REFERENCES products(id),

    -- Transaction Details
    transaction_type VARCHAR(50) NOT NULL, -- subscription_charge, one_time_purchase, refund, chargeback
    status VARCHAR(20) NOT NULL, -- pending, completed, failed, refunded, disputed

    -- Amounts
    currency VARCHAR(3) DEFAULT 'USD',
    subtotal DECIMAL(10, 2) NOT NULL,
    tax_amount DECIMAL(10, 2) DEFAULT 0,
    discount_amount DECIMAL(10, 2) DEFAULT 0,
    total_amount DECIMAL(10, 2) NOT NULL,
    net_amount DECIMAL(10, 2) NOT NULL, -- After refunds, fees

    -- Payment Information
    payment_method VARCHAR(50), -- card, paypal, bank_transfer
    payment_gateway VARCHAR(50), -- stripe, paypal
    gateway_transaction_id VARCHAR(255),
    gateway_fee DECIMAL(10, 2),

    -- Invoice
    invoice_number VARCHAR(50),
    invoice_url VARCHAR(500),
    invoice_sent_at TIMESTAMP,

    -- Referral Information
    referred_by_agent_id UUID REFERENCES agents(id),
    referral_chain JSONB, -- [{agent_id: X, level: 1}, {agent_id: Y, level: 2}, ...]

    -- ✅ CRITICAL: TRANSACTION-BASED COMMISSION RATES (USED FOR CALCULATIONS)
    -- These rates are copied from agent config or global config at creation time
    -- Admin can override these before finalizing the transaction
    commission_level_1_rate DECIMAL(10, 4), -- e.g., 10.0000 = 10%
    commission_level_2_rate DECIMAL(10, 4), -- e.g., 5.0000 = 5%
    commission_level_3_rate DECIMAL(10, 4), -- e.g., 2.0000 = 2%
    commission_level_4_rate DECIMAL(10, 4),
    commission_level_5_rate DECIMAL(10, 4),
    -- Add more levels as needed

    commission_config_source VARCHAR(50), -- 'agent_config', 'global_config', 'manual_override'
    commission_config_snapshot JSONB, -- Full snapshot of config used

    -- Tracking
    ip_address INET,
    user_agent TEXT,
    referrer_url TEXT,
    utm_source VARCHAR(100),
    utm_medium VARCHAR(100),
    utm_campaign VARCHAR(100),

    -- QuickBooks Integration
    quickbooks_transaction_id VARCHAR(100),
    quickbooks_synced_at TIMESTAMP,
    quickbooks_sync_status VARCHAR(20), -- pending, synced, failed

    -- Metadata
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP,

    INDEX idx_trans_user (user_id),
    INDEX idx_trans_status (status),
    INDEX idx_trans_number (transaction_number),
    INDEX idx_trans_agent (referred_by_agent_id),
    INDEX idx_trans_gateway (gateway_transaction_id),
    INDEX idx_trans_created (created_at DESC),
    INDEX idx_trans_quickbooks (quickbooks_sync_status)
);

-- Partition by month for performance
CREATE TABLE transactions_2025_01 PARTITION OF transactions
    FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');
-- Create partitions as needed for each month
```

#### payment_attempts
```sql
CREATE TABLE payment_attempts (
    id SERIAL PRIMARY KEY,
    transaction_id UUID REFERENCES transactions(id) ON DELETE CASCADE,
    subscription_id UUID REFERENCES subscriptions(id),

    attempt_number INTEGER NOT NULL,
    status VARCHAR(20) NOT NULL, -- success, failed, pending

    -- Failure details
    failure_code VARCHAR(50),
    failure_message TEXT,
    gateway_error JSONB,

    -- Amount
    amount DECIMAL(10, 2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'USD',

    -- Payment method
    payment_method_id VARCHAR(255),
    payment_method_type VARCHAR(50),

    -- Gateway response
    gateway_response JSONB,
    gateway_transaction_id VARCHAR(255),

    attempted_at TIMESTAMP DEFAULT NOW(),
    next_retry_at TIMESTAMP,

    INDEX idx_payment_attempts_trans (transaction_id),
    INDEX idx_payment_attempts_sub (subscription_id),
    INDEX idx_payment_attempts_next_retry (next_retry_at)
);
```

### 3.6 Commissions

#### commissions
```sql
CREATE TABLE commissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transaction_id UUID REFERENCES transactions(id) ON DELETE CASCADE,
    agent_id UUID REFERENCES agents(id) ON DELETE CASCADE,

    -- Level in referral chain
    level INTEGER NOT NULL, -- 1 = direct, 2 = second level, etc.

    -- Calculation Details (for audit and transparency)
    base_amount DECIMAL(10, 2) NOT NULL, -- Amount used for calculation
    commission_rate DECIMAL(10, 4) NOT NULL, -- Rate applied (from transaction record)
    commission_amount DECIMAL(10, 2) NOT NULL, -- Calculated commission
    currency VARCHAR(3) DEFAULT 'USD',

    -- Status
    status VARCHAR(20) DEFAULT 'pending', -- pending, approved, paid, cancelled, clawed_back

    -- Approval
    approved_at TIMESTAMP,
    approved_by UUID REFERENCES users(id),
    approval_notes TEXT,

    -- Payment
    paid_at TIMESTAMP,
    payment_id UUID, -- References commission_payments
    payment_reference VARCHAR(255),

    -- Clawback (refund scenario)
    clawed_back_at TIMESTAMP,
    clawback_reason TEXT,

    -- Fraud
    fraud_score DECIMAL(5, 2),
    fraud_flags JSONB,
    reviewed_at TIMESTAMP,
    reviewed_by UUID REFERENCES users(id),

    -- Metadata
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    INDEX idx_comm_agent (agent_id),
    INDEX idx_comm_transaction (transaction_id),
    INDEX idx_comm_status (status),
    INDEX idx_comm_level (level),
    INDEX idx_comm_created (created_at DESC)
);
```

#### commission_payments
```sql
CREATE TABLE commission_payments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id UUID REFERENCES agents(id) ON DELETE CASCADE,

    -- Payment details
    payment_method VARCHAR(50), -- bank_transfer, paypal, stripe_transfer
    currency VARCHAR(3) DEFAULT 'USD',
    total_amount DECIMAL(10, 2) NOT NULL,
    fee_amount DECIMAL(10, 2) DEFAULT 0,
    net_amount DECIMAL(10, 2) NOT NULL,

    -- Status
    status VARCHAR(20) DEFAULT 'pending', -- pending, processing, completed, failed, cancelled

    -- Payment details
    payment_details JSONB, -- Gateway-specific info
    gateway_transaction_id VARCHAR(255),
    gateway_payout_id VARCHAR(255),

    -- Dates
    requested_at TIMESTAMP,
    requested_by UUID REFERENCES users(id),
    approved_at TIMESTAMP,
    approved_by UUID REFERENCES users(id),
    processed_at TIMESTAMP,
    completed_at TIMESTAMP,

    -- Failure
    failure_reason TEXT,
    failure_code VARCHAR(50),

    -- QuickBooks
    quickbooks_expense_id VARCHAR(100),
    quickbooks_synced_at TIMESTAMP,

    -- Metadata
    notes TEXT,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    INDEX idx_comm_pay_agent (agent_id),
    INDEX idx_comm_pay_status (status),
    INDEX idx_comm_pay_requested (requested_at DESC)
);
```

#### commission_payment_items
```sql
CREATE TABLE commission_payment_items (
    id SERIAL PRIMARY KEY,
    payment_id UUID REFERENCES commission_payments(id) ON DELETE CASCADE,
    commission_id UUID REFERENCES commissions(id) ON DELETE CASCADE,
    amount DECIMAL(10, 2) NOT NULL,

    UNIQUE(payment_id, commission_id),

    INDEX idx_comm_pay_items_payment (payment_id),
    INDEX idx_comm_pay_items_commission (commission_id)
);
```

### 3.7 Referral Tracking

#### referral_clicks
```sql
CREATE TABLE referral_clicks (
    id BIGSERIAL PRIMARY KEY,
    agent_id UUID REFERENCES agents(id) ON DELETE CASCADE,
    session_id UUID NOT NULL,

    -- Click details
    clicked_at TIMESTAMP DEFAULT NOW(),
    ip_address INET,
    ip_hash VARCHAR(64), -- Hashed IP for privacy
    user_agent TEXT,
    device_type VARCHAR(50), -- desktop, mobile, tablet
    browser VARCHAR(50),
    os VARCHAR(50),

    -- Referrer information
    referrer_url TEXT,
    landing_page TEXT,

    -- UTM parameters
    utm_source VARCHAR(100),
    utm_medium VARCHAR(100),
    utm_campaign VARCHAR(100),
    utm_content VARCHAR(100),
    utm_term VARCHAR(100),

    -- Geographic
    country_code VARCHAR(2),
    country_name VARCHAR(100),
    city VARCHAR(100),
    region VARCHAR(100),

    -- Conversion tracking
    converted BOOLEAN DEFAULT FALSE,
    conversion_transaction_id UUID REFERENCES transactions(id),
    converted_at TIMESTAMP,

    INDEX idx_ref_clicks_agent (agent_id, clicked_at DESC),
    INDEX idx_ref_clicks_session (session_id),
    INDEX idx_ref_clicks_converted (converted) WHERE converted = TRUE,
    INDEX idx_ref_clicks_country (country_code)
);

-- Partition by month for performance
CREATE TABLE referral_clicks_2025_01 PARTITION OF referral_clicks
    FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');
```

### 3.8 Customer Locations

#### customer_locations
```sql
CREATE TABLE customer_locations (
    id SERIAL PRIMARY KEY,
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,

    location_type VARCHAR(20), -- billing, shipping, detected

    -- Address
    country_code VARCHAR(2) NOT NULL,
    country_name VARCHAR(100),
    state_province VARCHAR(100),
    city VARCHAR(100),
    postal_code VARCHAR(20),
    address_line1 TEXT,
    address_line2 TEXT,

    -- Coordinates
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),

    -- Timezone
    timezone VARCHAR(50),

    -- Priority
    is_primary BOOLEAN DEFAULT FALSE,

    -- Detection
    detected_from_ip INET,
    detected_at TIMESTAMP,

    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    INDEX idx_cust_loc_user (user_id),
    INDEX idx_cust_loc_country (country_code),
    INDEX idx_cust_loc_primary (user_id, is_primary) WHERE is_primary = TRUE
);
```

### 3.9 Configuration & System Settings

#### system_configs
```sql
CREATE TABLE system_configs (
    id SERIAL PRIMARY KEY,
    config_key VARCHAR(100) UNIQUE NOT NULL,
    config_value JSONB NOT NULL,
    data_type VARCHAR(50), -- string, number, boolean, json, array
    category VARCHAR(100), -- commission, subscription, payment, notification, general
    description TEXT,

    -- Security
    is_sensitive BOOLEAN DEFAULT FALSE, -- Mask in UI
    is_system BOOLEAN DEFAULT FALSE, -- Cannot be deleted

    -- SCD (optional for configs)
    effective_from TIMESTAMP DEFAULT NOW(),
    effective_to TIMESTAMP,
    is_current BOOLEAN DEFAULT TRUE,

    -- Audit
    modified_by UUID REFERENCES users(id),
    modified_at TIMESTAMP DEFAULT NOW(),

    INDEX idx_sys_config_key (config_key),
    INDEX idx_sys_config_category (category),
    INDEX idx_sys_config_current (is_current) WHERE is_current = TRUE
);
```

#### email_templates
```sql
CREATE TABLE email_templates (
    id SERIAL PRIMARY KEY,
    template_key VARCHAR(100) UNIQUE NOT NULL,
    template_name VARCHAR(255) NOT NULL,

    -- Email content
    subject VARCHAR(500) NOT NULL,
    body_html TEXT NOT NULL,
    body_text TEXT,

    -- Variables
    template_variables JSONB, -- Available variables: [{name, description, example}]

    -- Categorization
    category VARCHAR(100), -- transactional, marketing, dunning, admin
    subcategory VARCHAR(100),

    -- Status
    is_active BOOLEAN DEFAULT TRUE,

    -- Version control
    version INTEGER DEFAULT 1,
    parent_template_id INTEGER REFERENCES email_templates(id),

    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    created_by UUID REFERENCES users(id),

    INDEX idx_email_tpl_key (template_key),
    INDEX idx_email_tpl_category (category)
);
```

### 3.10 Analytics & Reporting Tables

#### fact_agent_performance_daily
```sql
CREATE TABLE fact_agent_performance_daily (
    id SERIAL PRIMARY KEY,
    date DATE NOT NULL,
    agent_id UUID REFERENCES agents(id) ON DELETE CASCADE,
    product_category_id INTEGER REFERENCES product_categories(id),

    -- Metrics
    clicks INTEGER DEFAULT 0,
    unique_visitors INTEGER DEFAULT 0,
    conversions INTEGER DEFAULT 0,
    gross_revenue DECIMAL(12, 2) DEFAULT 0,
    net_revenue DECIMAL(12, 2) DEFAULT 0,
    commissions_earned DECIMAL(10, 2) DEFAULT 0,
    commissions_paid DECIMAL(10, 2) DEFAULT 0,
    new_referrals INTEGER DEFAULT 0,
    active_referrals INTEGER DEFAULT 0,

    -- Calculated
    conversion_rate DECIMAL(5, 4),
    average_order_value DECIMAL(10, 2),

    updated_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(date, agent_id, product_category_id),

    INDEX idx_fact_agent_date (date DESC),
    INDEX idx_fact_agent_id (agent_id, date DESC)
);
```

#### dim_date
```sql
CREATE TABLE dim_date (
    id INTEGER PRIMARY KEY,
    date DATE UNIQUE NOT NULL,
    year INTEGER,
    quarter INTEGER,
    month INTEGER,
    week INTEGER,
    day_of_year INTEGER,
    day_of_month INTEGER,
    day_of_week INTEGER,
    is_weekend BOOLEAN,
    is_holiday BOOLEAN,
    month_name VARCHAR(20),
    day_name VARCHAR(20),
    fiscal_year INTEGER,
    fiscal_quarter INTEGER
);

-- Populate with 10 years of data
-- INSERT INTO dim_date ... (generate dates)
```

### 3.11 QuickBooks Integration

#### quickbooks_connections
```sql
CREATE TABLE quickbooks_connections (
    id SERIAL PRIMARY KEY,
    realm_id VARCHAR(100) UNIQUE NOT NULL, -- QuickBooks company ID
    company_name VARCHAR(255),

    -- OAuth tokens (encrypted)
    access_token_encrypted TEXT,
    refresh_token_encrypted TEXT,
    token_expires_at TIMESTAMP,

    -- Connection status
    status VARCHAR(20) DEFAULT 'active', -- active, expired, disconnected
    last_sync_at TIMESTAMP,
    last_sync_status VARCHAR(20),
    last_error TEXT,

    -- Configuration
    sync_settings JSONB, -- What to sync and how
    field_mappings JSONB, -- Custom field mappings

    -- Audit
    connected_at TIMESTAMP DEFAULT NOW(),
    connected_by UUID REFERENCES users(id),

    INDEX idx_qb_realm (realm_id),
    INDEX idx_qb_status (status)
);
```

#### quickbooks_sync_log
```sql
CREATE TABLE quickbooks_sync_log (
    id SERIAL PRIMARY KEY,
    connection_id INTEGER REFERENCES quickbooks_connections(id),
    sync_type VARCHAR(50), -- customer, invoice, payment, expense
    direction VARCHAR(20), -- to_quickbooks, from_quickbooks

    -- Sync details
    entity_type VARCHAR(50),
    entity_id UUID,
    quickbooks_id VARCHAR(100),

    status VARCHAR(20), -- success, failed, skipped
    error_message TEXT,

    -- Data
    request_data JSONB,
    response_data JSONB,

    synced_at TIMESTAMP DEFAULT NOW(),

    INDEX idx_qb_sync_connection (connection_id, synced_at DESC),
    INDEX idx_qb_sync_entity (entity_type, entity_id),
    INDEX idx_qb_sync_status (status)
);
```

---

## 4. Commission Rate System

### 4.1 Architecture: Transaction-Based Rates

**Key Principle**: Commission rates are **STORED** on each transaction record and used for calculations.

### 4.2 Rate Flow

```
1. Transaction Created
   ↓
2. Check Agent-Specific Rates (commission_configs_agent)
   ├─ If exists → Copy to transaction fields
   └─ If not exists → Check Global Rates
      ↓
3. Check Global Rates (commission_configs_global)
   ├─ If exists → Copy to transaction fields
   └─ If not exists → Use system defaults (0%)
      ↓
4. Store Rates on Transaction Record
   - commission_level_1_rate
   - commission_level_2_rate
   - commission_level_3_rate
   - commission_level_4_rate
   - commission_level_5_rate
   ↓
5. Admin Can Override (before transaction finalized)
   ↓
6. Transaction Finalized
   ↓
7. Commission Calculation (uses transaction.commission_level_X_rate)
   ↓
8. Create Commission Records
```

### 4.3 Django Model Example

```python
# models/transaction.py
from django.db import models
from decimal import Decimal

class Transaction(models.Model):
    # ... other fields ...

    # ✅ CRITICAL: Transaction-based commission rates
    commission_level_1_rate = models.DecimalField(
        max_digits=10, decimal_places=4, null=True,
        help_text="Commission rate for level 1 referrer (e.g., 10.0000 = 10%)"
    )
    commission_level_2_rate = models.DecimalField(
        max_digits=10, decimal_places=4, null=True
    )
    commission_level_3_rate = models.DecimalField(
        max_digits=10, decimal_places=4, null=True
    )
    commission_level_4_rate = models.DecimalField(
        max_digits=10, decimal_places=4, null=True
    )
    commission_level_5_rate = models.DecimalField(
        max_digits=10, decimal_places=4, null=True
    )

    commission_config_source = models.CharField(
        max_length=50,
        choices=[
            ('agent_config', 'Agent Configuration'),
            ('global_config', 'Global Configuration'),
            ('manual_override', 'Manual Override'),
            ('system_default', 'System Default'),
        ]
    )

    commission_config_snapshot = models.JSONField(
        null=True,
        help_text="Full snapshot of configuration used"
    )

    def populate_commission_rates(self):
        """
        Populate commission rates from agent config or global config
        Called when transaction is created
        """
        if not self.referred_by_agent_id:
            return

        # Try agent-specific rates first
        agent_configs = CommissionConfigAgent.objects.filter(
            agent_id=self.referred_by_agent_id,
            is_current=True
        ).order_by('level')

        if agent_configs.exists():
            # Use agent-specific rates
            for config in agent_configs:
                setattr(self, f'commission_level_{config.level}_rate', config.commission_value)
            self.commission_config_source = 'agent_config'
            self.commission_config_snapshot = {
                'source': 'agent',
                'agent_id': str(self.referred_by_agent_id),
                'configs': [
                    {
                        'level': c.level,
                        'rate': float(c.commission_value),
                        'type': c.commission_type
                    } for c in agent_configs
                ]
            }
        else:
            # Use global rates
            global_configs = CommissionConfigGlobal.objects.filter(
                is_current=True
            ).order_by('level')

            for config in global_configs:
                setattr(self, f'commission_level_{config.level}_rate', config.commission_value)
            self.commission_config_source = 'global_config'
            self.commission_config_snapshot = {
                'source': 'global',
                'configs': [
                    {
                        'level': c.level,
                        'rate': float(c.commission_value),
                        'type': c.commission_type
                    } for c in global_configs
                ]
            }

    def calculate_commissions(self):
        """
        Calculate commissions using rates stored on this transaction
        """
        if not self.referral_chain:
            return []

        commissions = []

        for referral in self.referral_chain:
            level = referral['level']
            agent_id = referral['agent_id']

            # Get rate from transaction (NOT from current config)
            rate_field = f'commission_level_{level}_rate'
            rate = getattr(self, rate_field)

            if rate is None or rate == 0:
                continue

            # Calculate commission
            commission_amount = self.total_amount * (rate / Decimal('100'))

            commissions.append({
                'agent_id': agent_id,
                'level': level,
                'rate': rate,
                'amount': commission_amount
            })

        return commissions
```

### 4.4 Admin Interface for Rate Override

```python
# admin.py
from django.contrib import admin

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    fieldsets = (
        ('Transaction Details', {
            'fields': ('transaction_number', 'user', 'product', 'total_amount')
        }),
        ('Commission Rates (Override if needed)', {
            'fields': (
                'commission_level_1_rate',
                'commission_level_2_rate',
                'commission_level_3_rate',
                'commission_level_4_rate',
                'commission_level_5_rate',
                'commission_config_source',
            ),
            'description': 'These rates will be used for commission calculations. '
                          'They were auto-populated from agent or global config. '
                          'You can override them here if needed.'
        }),
    )

    def save_model(self, request, obj, form, change):
        if not change:  # New transaction
            obj.populate_commission_rates()
        super().save_model(request, obj, form, change)
```

---

## 5. API Endpoints

### 5.1 API Structure

**Base URL**: `/api/v1/`

**Authentication**: JWT Bearer Token
```
Authorization: Bearer <access_token>
```

### 5.2 Endpoint Documentation

#### 5.2.1 Authentication

```
POST   /api/v1/auth/register
POST   /api/v1/auth/login
POST   /api/v1/auth/logout
POST   /api/v1/auth/refresh-token
POST   /api/v1/auth/password-reset
POST   /api/v1/auth/password-reset-confirm
POST   /api/v1/auth/verify-email
POST   /api/v1/auth/resend-verification
```

#### 5.2.2 Users

```
GET    /api/v1/users/me
PUT    /api/v1/users/me
PATCH  /api/v1/users/me
DELETE /api/v1/users/me
GET    /api/v1/users/:id (admin only)
GET    /api/v1/users/ (admin only)
```

#### 5.2.3 Agents

```
POST   /api/v1/agents/apply              # Apply to become agent
GET    /api/v1/agents/me                 # My agent profile
PUT    /api/v1/agents/me
GET    /api/v1/agents/:id                # Get agent details
GET    /api/v1/agents/                   # List agents (admin)
PUT    /api/v1/agents/:id/approve        # Approve agent (admin)
PUT    /api/v1/agents/:id/reject         # Reject agent (admin)
PUT    /api/v1/agents/:id/suspend        # Suspend agent (admin)
PUT    /api/v1/agents/:id/activate       # Activate agent (admin)

# Agent Dashboard
GET    /api/v1/agents/me/dashboard       # Dashboard data
GET    /api/v1/agents/me/stats           # Performance stats
GET    /api/v1/agents/me/referrals       # List of referrals
GET    /api/v1/agents/me/network         # Referral network tree
GET    /api/v1/agents/me/commissions     # Commission history
GET    /api/v1/agents/me/earnings        # Earnings summary

# Marketing Materials
GET    /api/v1/agents/me/marketing-materials
GET    /api/v1/agents/me/referral-link
```

#### 5.2.4 Referrals

```
POST   /api/v1/referrals/track-click     # Track referral click
GET    /api/v1/referrals/stats           # Referral statistics
GET    /api/v1/referrals/:sessionId      # Get referral session
```

#### 5.2.5 Products & Courses

```
GET    /api/v1/products/                 # List products
GET    /api/v1/products/:id              # Product details
POST   /api/v1/products/                 # Create product (admin)
PUT    /api/v1/products/:id              # Update product (admin)
DELETE /api/v1/products/:id              # Delete product (admin)

GET    /api/v1/products/categories/      # List categories
GET    /api/v1/products/:id/enroll       # Enroll in course
```

#### 5.2.6 Subscriptions

```
GET    /api/v1/subscriptions/            # My subscriptions
GET    /api/v1/subscriptions/:id         # Subscription details
POST   /api/v1/subscriptions/            # Create subscription
PUT    /api/v1/subscriptions/:id         # Update subscription
DELETE /api/v1/subscriptions/:id         # Cancel subscription
POST   /api/v1/subscriptions/:id/pause   # Pause subscription
POST   /api/v1/subscriptions/:id/resume  # Resume subscription
POST   /api/v1/subscriptions/:id/upgrade # Upgrade plan
POST   /api/v1/subscriptions/:id/downgrade # Downgrade plan
```

#### 5.2.7 Payments

```
POST   /api/v1/payments/create-intent    # Create payment intent (Stripe)
POST   /api/v1/payments/confirm          # Confirm payment
GET    /api/v1/payments/methods          # List payment methods
POST   /api/v1/payments/methods          # Add payment method
DELETE /api/v1/payments/methods/:id      # Delete payment method
PUT    /api/v1/payments/methods/:id/default # Set default
GET    /api/v1/payments/history          # Payment history
GET    /api/v1/payments/invoices         # List invoices
GET    /api/v1/payments/invoices/:id/download # Download invoice PDF
```

#### 5.2.8 Commissions

```
GET    /api/v1/commissions/              # List commissions (agent)
GET    /api/v1/commissions/:id           # Commission details
GET    /api/v1/commissions/summary       # Commission summary

# Admin
GET    /api/v1/admin/commissions/        # All commissions
PUT    /api/v1/admin/commissions/:id/approve
PUT    /api/v1/admin/commissions/:id/reject
```

#### 5.2.9 Commission Payments

```
POST   /api/v1/commission-payments/request # Request payout
GET    /api/v1/commission-payments/        # My payment requests
GET    /api/v1/commission-payments/:id     # Payment details

# Admin
GET    /api/v1/admin/commission-payments/
PUT    /api/v1/admin/commission-payments/:id/approve
PUT    /api/v1/admin/commission-payments/:id/process
PUT    /api/v1/admin/commission-payments/:id/complete
```

#### 5.2.10 Commission Configuration

```
# Global Configuration (Admin)
GET    /api/v1/admin/commission-config/global/
POST   /api/v1/admin/commission-config/global/
PUT    /api/v1/admin/commission-config/global/:id
GET    /api/v1/admin/commission-config/global/:id/history

# Agent-Specific Configuration (Admin)
GET    /api/v1/admin/commission-config/agents/:agentId
POST   /api/v1/admin/commission-config/agents/:agentId
PUT    /api/v1/admin/commission-config/agents/:agentId/:id
DELETE /api/v1/admin/commission-config/agents/:agentId/:id
```

#### 5.2.11 Transactions

```
GET    /api/v1/transactions/             # My transactions
GET    /api/v1/transactions/:id          # Transaction details

# Admin
GET    /api/v1/admin/transactions/
GET    /api/v1/admin/transactions/:id
PUT    /api/v1/admin/transactions/:id    # Update (including commission rates)
POST   /api/v1/admin/transactions/:id/recalculate-commissions
```

#### 5.2.12 Reporting

```
# Business Reports (Admin)
GET    /api/v1/reports/business/dashboard
GET    /api/v1/reports/business/revenue
GET    /api/v1/reports/business/customers
GET    /api/v1/reports/business/subscriptions
GET    /api/v1/reports/business/commissions
GET    /api/v1/reports/business/geographic
GET    /api/v1/reports/business/products
POST   /api/v1/reports/business/custom
POST   /api/v1/reports/business/export

# Agent Reports
GET    /api/v1/reports/agent/dashboard
GET    /api/v1/reports/agent/performance
GET    /api/v1/reports/agent/referrals
GET    /api/v1/reports/agent/earnings
GET    /api/v1/reports/agent/network
GET    /api/v1/reports/agent/benchmarking
POST   /api/v1/reports/agent/export
```

#### 5.2.13 QuickBooks Integration

```
GET    /api/v1/quickbooks/auth           # Get auth URL
POST   /api/v1/quickbooks/callback       # OAuth callback
GET    /api/v1/quickbooks/status         # Connection status
POST   /api/v1/quickbooks/disconnect
POST   /api/v1/quickbooks/sync/customers
POST   /api/v1/quickbooks/sync/invoices
POST   /api/v1/quickbooks/sync/payments
POST   /api/v1/quickbooks/sync/expenses
GET    /api/v1/quickbooks/sync/history
```

#### 5.2.14 Webhooks

```
POST   /api/v1/webhooks/stripe           # Stripe webhooks
POST   /api/v1/webhooks/paypal           # PayPal webhooks
```

---

## 6. Reporting System

### 6.1 Business Intelligence Reports

#### 6.1.1 Revenue Analytics
- **Total Revenue**: MRR, ARR, one-time revenue
- **Revenue Growth**: Month-over-month, year-over-year
- **Revenue by Product**: Breakdown by product/service type
- **Revenue by Channel**: Direct, referral, organic
- **Revenue Forecast**: Based on current subscriptions

#### 6.1.2 Customer Analytics
- **Customer Acquisition Cost (CAC)**
- **Customer Lifetime Value (LTV)**
- **LTV:CAC Ratio**
- **Churn Rate**: Monthly, annual
- **Retention Rate**: Cohort analysis
- **New Customers**: By period, by source

#### 6.1.3 Subscription Analytics
- **Active Subscriptions**: By plan, by status
- **Subscription Growth**: New, churned, reactivated
- **Plan Distribution**: Percentage by plan type
- **Upgrades/Downgrades**: Frequency and impact
- **Trial Conversion Rate**
- **Failed Payment Rate**

#### 6.1.4 Commission Analytics
- **Total Commission Paid**: By period
- **Pending Commissions**: Amount awaiting approval/payment
- **Commission by Level**: L1, L2, L3 breakdown
- **Top Earning Agents**: Leaderboard
- **Commission to Revenue Ratio**
- **Average Commission per Transaction**

#### 6.1.5 Geographic Analytics
- **Customer Distribution Map**: Heat map by country/region
- **Revenue by Country**: Top performing regions
- **Conversion Rate by Country**
- **Popular Products by Region**

### 6.2 Agent Success Reports

#### 6.2.1 Personal Dashboard
```
┌─────────────────────────────────────────────────────────┐
│  Agent Dashboard                                         │
├─────────────────────────────────────────────────────────┤
│  This Month:                                            │
│  • Clicks: 1,234            • Conversions: 45           │
│  • Revenue Generated: $12,500  • Earnings: $1,250      │
│  • Active Referrals: 120    • New Referrals: 15        │
├─────────────────────────────────────────────────────────┤
│  [Revenue Chart] [Conversion Funnel] [Network Tree]    │
├─────────────────────────────────────────────────────────┤
│  Goals & Insights:                                      │
│  🎯 5 more conversions to reach bonus tier             │
│  📈 Your conversion rate is 12% higher than average    │
│  💡 Tuesday emails have 3x better conversion rate      │
└─────────────────────────────────────────────────────────┘
```

#### 6.2.2 Performance Reports
- **Conversion Funnel**:
  - Clicks → Visitors → Sign-ups → Purchases
  - Drop-off analysis at each stage
- **Channel Performance**:
  - Email, social media, direct link performance
  - Best performing channels
- **Time Analysis**:
  - Best days/times for conversions
  - Seasonal trends
- **Product Performance**:
  - Which products you sell most
  - Commission per product

#### 6.2.3 Benchmarking Reports
- **Your Rank**: Compared to all agents
- **Performance Percentile**: Top 10%, 25%, etc.
- **Average Comparisons**:
  - Your conversion rate vs. average
  - Your earnings vs. average
  - Your network size vs. average
- **Gap Analysis**: What top performers do differently

#### 6.2.4 Network Visualization
- **Genealogy Tree**: Visual representation of referral network
- **Network Stats**:
  - Total network size
  - Active vs. inactive referrals
  - Network depth (how many levels)
  - Network width (direct referrals)
- **Network Growth**: Over time

#### 6.2.5 Earnings Reports
- **Commission Breakdown**:
  - By level (L1, L2, L3)
  - By product
  - By period
- **Payment History**: All past payouts
- **Pending Earnings**: Available for withdrawal
- **Projected Earnings**: Based on current subscriptions
- **Earnings Milestones**: Progress to next tier/bonus

#### 6.2.6 Actionable Insights
- **Recommendations**:
  - "Send referrals to Product X (highest conversion)"
  - "Contact inactive referrals from last month"
  - "Share on Tuesday mornings (best conversion time)"
- **Opportunities**:
  - "3 referrals close to purchasing - follow up now"
  - "Seasonal promotion starting - good time to share"
- **Alerts**:
  - "New bonus tier unlocked!"
  - "Payment processed: $X deposited"

### 6.3 Report Features

#### 6.3.1 Date Range Selection
- Predefined: Today, This Week, This Month, This Quarter, This Year
- Custom: Select start and end date
- Comparison: vs. Previous Period, vs. Same Period Last Year

#### 6.3.2 Export Formats
- **Excel**: Full data with formatting
- **PDF**: Formatted reports with charts
- **CSV**: Raw data for further analysis

#### 6.3.3 Scheduled Reports
- **Email Delivery**: Daily, weekly, monthly summaries
- **Recipients**: Multiple email addresses
- **Customization**: Choose metrics to include

#### 6.3.4 Interactive Features
- **Drill-Down**: Click chart segments for details
- **Filtering**: Filter by product, agent, region, etc.
- **Sorting**: Sort tables by any column
- **Search**: Find specific transactions, agents, etc.

---

## 7. QuickBooks Integration

### 7.1 Integration Overview

**Purpose**: Sync financial data between platform and QuickBooks Online

**Scope**:
- Customers → QuickBooks Customers
- Transactions → QuickBooks Invoices/Sales Receipts
- Payments → QuickBooks Payments
- Commission Payouts → QuickBooks Expenses

### 7.2 Authentication Flow

```
1. Admin clicks "Connect to QuickBooks" in settings
   ↓
2. Backend generates OAuth URL
   ↓
3. User redirected to Intuit OAuth page
   ↓
4. User authorizes connection
   ↓
5. Intuit redirects back with auth code
   ↓
6. Backend exchanges code for tokens
   ↓
7. Store encrypted tokens in database
   ↓
8. Connection established ✅
```

### 7.3 Sync Strategy

#### 7.3.1 Customer Sync
```python
# Sync customers to QuickBooks
def sync_customer_to_quickbooks(user):
    """
    Create or update customer in QuickBooks
    """
    qb_client = get_quickbooks_client()

    # Check if customer already exists
    if user.quickbooks_customer_id:
        # Update existing
        customer = qb_client.get('Customer', user.quickbooks_customer_id)
    else:
        # Create new
        customer = Customer()

    # Map fields
    customer.DisplayName = f"{user.first_name} {user.last_name}"
    customer.GivenName = user.first_name
    customer.FamilyName = user.last_name
    customer.PrimaryEmailAddr = {'Address': user.email}
    customer.PrimaryPhone = {'FreeFormNumber': user.phone}

    # Save
    customer.save(qb_client)

    # Store QuickBooks ID
    user.quickbooks_customer_id = customer.Id
    user.save()

    return customer
```

#### 7.3.2 Invoice Sync
```python
# Sync transaction to QuickBooks as invoice
def sync_transaction_to_quickbooks(transaction):
    """
    Create invoice in QuickBooks for subscription charge
    """
    qb_client = get_quickbooks_client()

    # Ensure customer exists in QuickBooks
    if not transaction.user.quickbooks_customer_id:
        sync_customer_to_quickbooks(transaction.user)

    # Create invoice
    invoice = Invoice()
    invoice.CustomerRef = {
        'value': transaction.user.quickbooks_customer_id
    }

    # Invoice line item
    line = SalesItemLine()
    line.Amount = float(transaction.total_amount)
    line.Description = f"{transaction.product.name} - {transaction.transaction_type}"

    # Get or create item in QuickBooks
    item_id = get_or_create_qb_item(transaction.product)
    line.SalesItemLineDetail = {
        'ItemRef': {'value': item_id},
        'UnitPrice': float(transaction.total_amount),
        'Qty': 1
    }

    invoice.Line = [line]

    # Tax
    if transaction.tax_amount > 0:
        invoice.TxnTaxDetail = {
            'TotalTax': float(transaction.tax_amount)
        }

    # Save
    invoice.save(qb_client)

    # Store QuickBooks ID
    transaction.quickbooks_transaction_id = invoice.Id
    transaction.quickbooks_synced_at = timezone.now()
    transaction.quickbooks_sync_status = 'synced'
    transaction.save()

    # Log
    QuickBooksSync Log.objects.create(
        connection_id=get_active_connection().id,
        sync_type='invoice',
        direction='to_quickbooks',
        entity_type='transaction',
        entity_id=transaction.id,
        quickbooks_id=invoice.Id,
        status='success'
    )

    return invoice
```

#### 7.3.3 Payment Sync
```python
# Sync payment to QuickBooks
def sync_payment_to_quickbooks(payment_attempt):
    """
    Record payment against invoice in QuickBooks
    """
    if payment_attempt.status != 'success':
        return

    transaction = payment_attempt.transaction
    if not transaction.quickbooks_transaction_id:
        sync_transaction_to_quickbooks(transaction)

    qb_client = get_quickbooks_client()

    # Create payment
    payment = Payment()
    payment.CustomerRef = {
        'value': transaction.user.quickbooks_customer_id
    }
    payment.TotalAmt = float(payment_attempt.amount)

    # Link to invoice
    payment.Line = [{
        'Amount': float(payment_attempt.amount),
        'LinkedTxn': [{
            'TxnId': transaction.quickbooks_transaction_id,
            'TxnType': 'Invoice'
        }]
    }]

    # Payment method
    payment_method_ref = map_payment_method(payment_attempt.payment_method_type)
    payment.PaymentMethodRef = {'value': payment_method_ref}

    # Save
    payment.save(qb_client)

    return payment
```

#### 7.3.4 Commission Payout Sync
```python
# Sync commission payout as expense in QuickBooks
def sync_commission_payout_to_quickbooks(commission_payment):
    """
    Create expense in QuickBooks for commission payout
    """
    if commission_payment.status != 'completed':
        return

    qb_client = get_quickbooks_client()

    # Create expense (or bill for agents registered as vendors)
    purchase = Purchase()
    purchase.PaymentType = 'Cash'
    purchase.TotalAmt = float(commission_payment.total_amount)

    # Account (Commission Expense account in QB)
    purchase.AccountRef = {
        'value': get_commission_expense_account_id()
    }

    # Line item
    line = AccountBasedExpenseLine()
    line.Amount = float(commission_payment.total_amount)
    line.AccountRef = {
        'value': get_commission_expense_account_id()
    }
    line.Description = f"Commission payout to {commission_payment.agent.user.get_full_name()}"

    purchase.Line = [line]

    # Entity (agent as vendor if registered, otherwise use note)
    if commission_payment.agent.quickbooks_vendor_id:
        purchase.EntityRef = {
            'value': commission_payment.agent.quickbooks_vendor_id,
            'type': 'Vendor'
        }

    # Save
    purchase.save(qb_client)

    # Update record
    commission_payment.quickbooks_expense_id = purchase.Id
    commission_payment.quickbooks_synced_at = timezone.now()
    commission_payment.save()

    return purchase
```

### 7.4 Sync Configuration

#### 7.4.1 Admin Settings UI
```
┌─────────────────────────────────────────────────────────┐
│  QuickBooks Integration Settings                        │
├─────────────────────────────────────────────────────────┤
│  Connection Status: ✅ Connected                        │
│  Company: ABC Company Inc.                              │
│  Last Sync: 2025-11-21 10:30 AM                        │
│                                                          │
│  [Disconnect] [Test Connection]                         │
├─────────────────────────────────────────────────────────┤
│  Sync Settings:                                         │
│  □ Auto-sync new customers                             │
│  □ Auto-sync transactions (invoices)                   │
│  □ Auto-sync payments                                  │
│  □ Auto-sync commission payouts (expenses)             │
│                                                          │
│  Sync Frequency:                                        │
│  ◉ Real-time  ○ Hourly  ○ Daily  ○ Manual              │
├─────────────────────────────────────────────────────────┤
│  Field Mappings:                                        │
│  Platform Field     →    QuickBooks Field              │
│  Customer Email     →    Primary Email                  │
│  Product Name       →    Item Description               │
│  [Customize Mappings]                                   │
├─────────────────────────────────────────────────────────┤
│  Manual Sync Actions:                                   │
│  [Sync All Customers] [Sync Transactions]              │
│  [Sync Payments] [Sync Payouts]                        │
│                                                          │
│  [View Sync History] [Download Sync Log]               │
└─────────────────────────────────────────────────────────┘
```

### 7.5 Error Handling

```python
# Robust error handling for QuickBooks API
def sync_with_retry(sync_function, *args, max_retries=3):
    """
    Retry QuickBooks sync with exponential backoff
    """
    for attempt in range(max_retries):
        try:
            result = sync_function(*args)
            return result
        except AuthorizationException:
            # Token expired, refresh and retry
            refresh_quickbooks_token()
            if attempt == max_retries - 1:
                raise
        except QuickbooksException as e:
            # Log error
            logger.error(f"QuickBooks sync failed: {e}")
            if attempt == max_retries - 1:
                # Final failure, log and notify admin
                notify_admin_of_sync_failure(sync_function.__name__, e)
                raise
            # Wait before retry (exponential backoff)
            time.sleep(2 ** attempt)
```

---

## 8. Docker Setup

### 8.1 Project Structure

```
reanalytics/
├── backend/                 # Django application
│   ├── apps/
│   │   ├── users/
│   │   ├── agents/
│   │   ├── products/
│   │   ├── subscriptions/
│   │   ├── transactions/
│   │   ├── commissions/
│   │   ├── reports/
│   │   └── quickbooks/
│   ├── config/             # Django settings
│   ├── requirements.txt
│   ├── Dockerfile
│   └── manage.py
├── frontend/               # Next.js application
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   ├── lib/
│   │   └── hooks/
│   ├── package.json
│   ├── Dockerfile
│   └── next.config.js
├── docker-compose.yml
├── docker-compose.prod.yml
├── .env.example
├── .dockerignore
└── nginx/
    ├── nginx.conf
    └── Dockerfile
```

### 8.2 Docker Compose Configuration

#### docker-compose.yml (Development)
```yaml
version: '3.9'

services:
  # PostgreSQL Database
  db:
    image: postgres:15-alpine
    container_name: reanalytics_db
    volumes:
      - postgres_data:/var/lib/postgresql/data
    environment:
      POSTGRES_DB: ${DB_NAME:-reanalytics}
      POSTGRES_USER: ${DB_USER:-postgres}
      POSTGRES_PASSWORD: ${DB_PASSWORD:-postgres}
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${DB_USER:-postgres}"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Redis Cache
  redis:
    image: redis:7-alpine
    container_name: reanalytics_redis
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 5

  # Django Backend
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: reanalytics_backend
    command: python manage.py runserver 0.0.0.0:8000
    volumes:
      - ./backend:/app
      - static_volume:/app/staticfiles
      - media_volume:/app/media
    ports:
      - "8000:8000"
    environment:
      - DEBUG=True
      - DATABASE_URL=postgresql://${DB_USER:-postgres}:${DB_PASSWORD:-postgres}@db:5432/${DB_NAME:-reanalytics}
      - REDIS_URL=redis://redis:6379/0
      - CELERY_BROKER_URL=redis://redis:6379/0
      - SECRET_KEY=${SECRET_KEY}
      - ALLOWED_HOSTS=localhost,127.0.0.1
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy

  # Celery Worker
  celery_worker:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: reanalytics_celery_worker
    command: celery -A config worker --loglevel=info
    volumes:
      - ./backend:/app
    environment:
      - DEBUG=True
      - DATABASE_URL=postgresql://${DB_USER:-postgres}:${DB_PASSWORD:-postgres}@db:5432/${DB_NAME:-reanalytics}
      - REDIS_URL=redis://redis:6379/0
      - CELERY_BROKER_URL=redis://redis:6379/0
    depends_on:
      - db
      - redis
      - backend

  # Celery Beat (Scheduler)
  celery_beat:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: reanalytics_celery_beat
    command: celery -A config beat --loglevel=info
    volumes:
      - ./backend:/app
    environment:
      - DEBUG=True
      - DATABASE_URL=postgresql://${DB_USER:-postgres}:${DB_PASSWORD:-postgres}@db:5432/${DB_NAME:-reanalytics}
      - REDIS_URL=redis://redis:6379/0
      - CELERY_BROKER_URL=redis://redis:6379/0
    depends_on:
      - db
      - redis
      - backend

  # Flower (Celery Monitoring)
  flower:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: reanalytics_flower
    command: celery -A config flower --port=5555
    ports:
      - "5555:5555"
    environment:
      - CELERY_BROKER_URL=redis://redis:6379/0
      - CELERY_RESULT_BACKEND=redis://redis:6379/0
    depends_on:
      - redis
      - celery_worker

  # Next.js Frontend
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    container_name: reanalytics_frontend
    command: npm run dev
    volumes:
      - ./frontend:/app
      - /app/node_modules
      - /app/.next
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
      - NODE_ENV=development
    depends_on:
      - backend

volumes:
  postgres_data:
  redis_data:
  static_volume:
  media_volume:
```

### 8.3 Backend Dockerfile

```dockerfile
# backend/Dockerfile
FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Set work directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Copy project
COPY . .

# Create directories
RUN mkdir -p /app/staticfiles /app/media

# Collect static files (production)
# RUN python manage.py collectstatic --noinput

# Run migrations (development)
# CMD python manage.py migrate && python manage.py runserver 0.0.0.0:8000

EXPOSE 8000
```

### 8.4 Frontend Dockerfile

```dockerfile
# frontend/Dockerfile
FROM node:18-alpine

# Set work directory
WORKDIR /app

# Install dependencies
COPY package*.json ./
RUN npm ci

# Copy project files
COPY . .

# Development
CMD ["npm", "run", "dev"]

# Production build (commented for dev)
# RUN npm run build
# CMD ["npm", "start"]

EXPOSE 3000
```

### 8.5 Environment Variables

#### .env.example
```bash
# Django
SECRET_KEY=your-secret-key-here-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DB_NAME=reanalytics
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=db
DB_PORT=5432
DATABASE_URL=postgresql://postgres:postgres@db:5432/reanalytics

# Redis
REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/0

# Stripe
STRIPE_PUBLIC_KEY=pk_test_xxxxx
STRIPE_SECRET_KEY=sk_test_xxxxx
STRIPE_WEBHOOK_SECRET=whsec_xxxxx

# PayPal
PAYPAL_MODE=sandbox
PAYPAL_CLIENT_ID=xxxxx
PAYPAL_CLIENT_SECRET=xxxxx

# Email (Brevo)
BREVO_API_KEY=xxxxx
DEFAULT_FROM_EMAIL=noreply@yourdomain.com

# Storage (Cloudflare R2)
AWS_ACCESS_KEY_ID=xxxxx
AWS_SECRET_ACCESS_KEY=xxxxx
AWS_STORAGE_BUCKET_NAME=your-bucket
AWS_S3_ENDPOINT_URL=https://account-id.r2.cloudflarestorage.com

# Sentry (optional)
SENTRY_DSN=https://xxxxx@sentry.io/xxxxx

# QuickBooks
QUICKBOOKS_CLIENT_ID=xxxxx
QUICKBOOKS_CLIENT_SECRET=xxxxx
QUICKBOOKS_ENVIRONMENT=sandbox

# Frontend
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
NEXT_PUBLIC_STRIPE_PUBLIC_KEY=pk_test_xxxxx
```

### 8.6 Development Commands

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Run Django commands
docker-compose exec backend python manage.py makemigrations
docker-compose exec backend python manage.py migrate
docker-compose exec backend python manage.py createsuperuser
docker-compose exec backend python manage.py shell

# Run tests
docker-compose exec backend pytest

# Access database
docker-compose exec db psql -U postgres -d reanalytics

# Stop all services
docker-compose down

# Stop and remove volumes (⚠️ deletes data)
docker-compose down -v

# Rebuild containers
docker-compose build
docker-compose up -d --build
```

---

## 9. Development Phases

### Phase 1: Foundation & Setup (Weeks 1-4)

**Week 1-2: Environment & Infrastructure**
- Set up Docker Compose environment
- Initialize Django project with apps structure
- Initialize Next.js project with TypeScript
- Configure PostgreSQL and Redis
- Set up Git repository and branching strategy
- Create CI/CD pipeline (GitHub Actions)
- Set up development environments for all team members

**Week 3-4: Authentication & Core Models**
- Implement user model and authentication
- JWT token system
- User registration and email verification
- Password reset flow
- Role-based access control (RBAC)
- Create basic admin panel
- Set up API documentation (drf-spectacular)

**Deliverables:**
- ✅ Docker environment running
- ✅ Users can register, login, reset password
- ✅ Admin panel accessible
- ✅ API documentation live

### Phase 2: Referral System Core (Weeks 5-10)

**Week 5-6: Agent System**
- Agent model and application flow
- Referral link generation
- Agent approval workflow
- Agent profile management
- Agent hierarchy tracking (multi-level)

**Week 7-8: Referral Tracking**
- Click tracking system
- Session management
- Geographic detection (IP geolocation)
- UTM parameter tracking
- Conversion tracking
- Fraud detection basics (IP, email validation)

**Week 9-10: Commission Configuration**
- Global commission config (SCD Type 2)
- Agent-specific commission config (SCD Type 2)
- Commission rate inheritance logic
- Transaction-based rate population
- Admin interface for configuration
- Configuration history and audit trail

**Deliverables:**
- ✅ Agents can apply and get approved
- ✅ Unique referral links generated
- ✅ Clicks tracked with full details
- ✅ Commission rates configurable
- ✅ Multi-level hierarchy supported

### Phase 3: Subscription & Payment (Weeks 11-16)

**Week 11-12: Product & Pricing**
- Product catalog (courses, services, certifications)
- Product categories
- Product pricing with SCD Type 2
- Course curriculum builder
- Product media management

**Week 13-14: Subscription Management**
- Subscription model and lifecycle
- Multiple billing periods
- Trial period support
- Pause/resume functionality
- Upgrade/downgrade flows
- Proration calculations

**Week 15-16: Payment Processing**
- Stripe integration (subscriptions, payments)
- PayPal integration
- Payment method management
- Invoice generation (PDF)
- Receipt generation
- Payment attempt tracking
- Webhook handlers (Stripe, PayPal)

**Deliverables:**
- ✅ Products can be created and managed
- ✅ Subscriptions work end-to-end
- ✅ Payments processed successfully
- ✅ Invoices generated automatically
- ✅ Webhooks handle payment events

### Phase 4: Reporting & Analytics (Weeks 17-22)

**Week 17-18: Business Intelligence**
- Business dashboard
- Revenue analytics
- Customer analytics (CAC, LTV, churn)
- Subscription analytics
- Commission analytics
- Geographic analytics

**Week 19-20: Agent Reports**
- Agent dashboard
- Performance metrics
- Referral funnel
- Earnings reports
- Network visualization
- Benchmarking system

**Week 21-22: Report Features**
- Date range selection
- Export functionality (Excel, PDF, CSV)
- Scheduled reports
- Email delivery
- Custom report builder
- Interactive charts (Recharts, Plotly)

**Deliverables:**
- ✅ Comprehensive business dashboard
- ✅ Agent success dashboards
- ✅ All reports exportable
- ✅ Scheduled reports working
- ✅ Real-time analytics

### Phase 5: QuickBooks Integration (Weeks 23-24)

**Week 23: QuickBooks Setup**
- OAuth authentication flow
- Connection management
- Token refresh logic
- Customer sync
- Product/item sync

**Week 24: Financial Sync**
- Transaction sync (invoices)
- Payment sync
- Commission payout sync (expenses)
- Sync logging and error handling
- Admin configuration UI

**Deliverables:**
- ✅ QuickBooks connected
- ✅ Customers synced
- ✅ Transactions synced as invoices
- ✅ Payments recorded
- ✅ Commission payouts as expenses
- ✅ Sync history visible

### Phase 6: Advanced Features (Weeks 25-28)

**Week 25: Commission Payments**
- Commission payment request system
- Approval workflow
- Stripe Connect integration (payouts)
- PayPal Payouts integration
- Payment batch processing
- Tax form generation (1099)

**Week 26: Dunning Management**
- Smart payment retry logic
- Dunning email campaigns
- Card expiration alerts
- Pre-dunning notifications
- Recovery tracking
- Grace period management

**Week 27: Fraud Detection**
- Risk scoring system
- Manual review queue
- IP address monitoring
- Email validation
- Velocity checks
- Device fingerprinting

**Week 28: Notifications & Communications**
- Email template system
- Multi-channel notifications (email, SMS)
- Notification preferences
- Automated campaigns
- Transactional emails
- Marketing emails

**Deliverables:**
- ✅ Commission payments automated
- ✅ Dunning reduces failed payments
- ✅ Fraud detection catches suspicious activity
- ✅ Email system fully functional

### Phase 7: Testing & QA (Weeks 29-30)

**Week 29: Testing**
- Unit tests (80%+ coverage)
- Integration tests
- API endpoint tests
- Frontend component tests
- End-to-end tests (Playwright)
- Load testing (simulate 1000+ users)
- Security testing

**Week 30: Bug Fixes & Polish**
- Bug triage and fixes
- Performance optimization
- UI/UX improvements
- Accessibility improvements
- Browser compatibility testing
- Mobile responsiveness

**Deliverables:**
- ✅ Test coverage >80%
- ✅ All critical bugs fixed
- ✅ Performance optimized
- ✅ Security vulnerabilities addressed

### Phase 8: Deployment & Launch (Weeks 31-32)

**Week 31: Deployment**
- Production infrastructure setup
- Database migration to production
- Environment configuration
- SSL certificates
- CDN setup (Cloudflare)
- Monitoring setup (Sentry, Grafana)
- Backup automation

**Week 32: Beta Launch**
- Beta user onboarding
- User training materials
- Documentation (user guides, API docs)
- Support system setup
- Feedback collection
- Iterative improvements

**Deliverables:**
- ✅ Platform deployed to production
- ✅ Beta users onboarded
- ✅ Documentation complete
- ✅ Monitoring active
- ✅ Ready for general launch

---

## 10. Security Considerations

### 10.1 Authentication & Authorization

**Implementation:**
- JWT-based authentication with refresh tokens
- Token expiration and rotation
- OAuth2 for third-party integrations
- Two-factor authentication (2FA) for agents and admins
- Role-based access control (RBAC)
- Permission-based API access

### 10.2 Data Protection

**Encryption:**
- Sensitive data encrypted at rest (bank accounts, tax IDs)
- TLS 1.3 for data in transit
- Encrypted database backups
- Secure password hashing (Argon2)

**GDPR Compliance:**
- Right to be forgotten (data anonymization)
- Data export functionality
- Consent management
- Privacy policy and terms

### 10.3 API Security

**Protection:**
- Rate limiting (django-ratelimit)
- CORS configuration
- CSRF protection
- SQL injection prevention (ORM parameterized queries)
- XSS prevention (input sanitization)
- API versioning

### 10.4 Payment Security

**PCI Compliance:**
- Never store credit card numbers
- Use tokenization (Stripe, PayPal)
- PCI DSS compliance via payment gateways
- Secure webhook signature verification

### 10.5 Monitoring & Logging

**Observability:**
- Error tracking (Sentry)
- Security logging (failed logins, suspicious activity)
- Audit trails (all financial transactions)
- Performance monitoring
- Uptime monitoring

---

## 11. Next Steps

### Immediate Actions (This Week)

1. **Review this document** and provide feedback
2. **Set up development environment**:
   ```bash
   cd /mnt/d/scripts_path/reanalytics
   cp .env.example .env
   # Edit .env with your settings
   docker-compose up -d
   ```
3. **Create project structure**:
   - Initialize Django project
   - Initialize Next.js project
   - Set up Git repository
4. **Start Phase 1 development**

### Questions to Answer

1. **Domain Name**: Do you have a domain name selected?
2. **Branding**: Company name, logo, colors?
3. **Initial Commission Rates**: What are your default rates for L1, L2, L3?
4. **Payment Thresholds**: Minimum payout amount for agents?
5. **Beta Testers**: Do you have existing customers who can beta test?

### Ready to Build?

This technical specification provides the complete blueprint. We have:
- ✅ Complete database schema
- ✅ Transaction-based commission rate system
- ✅ API endpoint documentation
- ✅ QuickBooks integration plan
- ✅ Comprehensive reporting design
- ✅ Docker environment ready
- ✅ 32-week development roadmap
- ✅ Free/open-source tool stack

**Let's start building!** 🚀

Would you like me to:
1. Start implementing Phase 1 (Django setup)?
2. Create the database migration files?
3. Set up the Docker environment?
4. Generate the initial project structure?
