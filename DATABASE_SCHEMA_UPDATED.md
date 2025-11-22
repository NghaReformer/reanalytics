# ReAnalytics & Consulting - Updated Database Schema

## Configuration Settings

### Branding Configuration (Centralized)
```python
# Default settings stored in database
BRANDING = {
    'company_name': 'ReAnalytics & Consulting',
    'company_short_name': 'ReAnalytics',
    'logo_url': '/static/images/logo.png',
    'favicon_url': '/static/images/favicon.ico',
    'primary_color': '#3b4cca',  # Blue from logo
    'secondary_color': '#f9ed32', # Yellow from logo
    'accent_color_1': '#ff1f8f',  # Pink from logo
    'accent_color_2': '#00d084',  # Green from logo
    'theme_mode': 'light',  # light, dark, auto
}

# Commission Configuration
COMMISSION_DEFAULTS = {
    'level_1_rate': 10.00,  # 10%
    'level_2_rate': 5.00,   # 5%
    'level_3_rate': 2.00,   # 2%
    'minimum_payout': 10.00,  # $10
    'payment_frequency': 'weekly',  # weekly, bi-weekly, monthly
}
```

---

## Updated Database Schema

### 1. System Configuration Tables

#### system_branding
```sql
CREATE TABLE system_branding (
    id SERIAL PRIMARY KEY,
    config_key VARCHAR(100) UNIQUE NOT NULL,
    config_value TEXT NOT NULL,
    category VARCHAR(50), -- 'colors', 'logos', 'text', 'theme'
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    updated_at TIMESTAMP DEFAULT NOW(),
    updated_by UUID REFERENCES users(id)
);

-- Insert default branding
INSERT INTO system_branding (config_key, config_value, category) VALUES
('company_name', 'ReAnalytics & Consulting', 'text'),
('company_short_name', 'ReAnalytics', 'text'),
('primary_color', '#3b4cca', 'colors'),
('secondary_color', '#f9ed32', 'colors'),
('accent_color_1', '#ff1f8f', 'colors'),
('accent_color_2', '#00d084', 'colors'),
('logo_url', '/static/images/logo.png', 'logos'),
('favicon_url', '/static/images/favicon.ico', 'logos'),
('theme_mode', 'light', 'theme');
```

### 2. Geographic & Organizational Tables

#### countries
```sql
CREATE TABLE countries (
    id SERIAL PRIMARY KEY,
    country_code VARCHAR(2) UNIQUE NOT NULL, -- ISO 3166-1 alpha-2
    country_name VARCHAR(100) NOT NULL,
    region VARCHAR(100), -- Continent or major region
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW()
);
```

#### regions
```sql
-- Hierarchical regions (can be states, provinces, districts, etc.)
CREATE TABLE regions (
    id SERIAL PRIMARY KEY,
    country_id INTEGER REFERENCES countries(id),
    region_level INTEGER NOT NULL, -- 1 = Region 1, 2 = Region 2, etc.
    region_code VARCHAR(20),
    region_name VARCHAR(100) NOT NULL,
    parent_region_id INTEGER REFERENCES regions(id),
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),

    INDEX idx_regions_country (country_id),
    INDEX idx_regions_parent (parent_region_id),
    INDEX idx_regions_level (region_level)
);

-- Examples:
-- Uganda, Region 1: Western, Central, Eastern, Northern
-- Region 2: Districts within regions
```

#### schools
```sql
-- Schools/Organizations/Universities
CREATE TABLE schools (
    id SERIAL PRIMARY KEY,
    school_name VARCHAR(255) NOT NULL,
    school_code VARCHAR(50) UNIQUE,
    school_type VARCHAR(50), -- university, college, high_school, organization, company

    -- Location
    country_id INTEGER REFERENCES countries(id),
    region_id INTEGER REFERENCES regions(id),
    city VARCHAR(100),
    address TEXT,
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),

    -- Contact
    phone VARCHAR(50),
    email VARCHAR(255),
    website VARCHAR(500),

    -- Status
    is_active BOOLEAN DEFAULT TRUE,

    -- Metadata
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    INDEX idx_schools_name (school_name),
    INDEX idx_schools_code (school_code),
    INDEX idx_schools_type (school_type),
    INDEX idx_schools_region (region_id)
);
```

#### school_faculties
```sql
-- Faculties/Departments within schools
CREATE TABLE school_faculties (
    id SERIAL PRIMARY KEY,
    school_id INTEGER REFERENCES schools(id) ON DELETE CASCADE,
    faculty_name VARCHAR(255) NOT NULL,
    faculty_code VARCHAR(50),
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),

    INDEX idx_faculties_school (school_id),
    UNIQUE(school_id, faculty_code)
);
```

#### specializations
```sql
-- Specializations/Majors within faculties
CREATE TABLE specializations (
    id SERIAL PRIMARY KEY,
    faculty_id INTEGER REFERENCES school_faculties(id) ON DELETE CASCADE,
    specialization_name VARCHAR(255) NOT NULL,
    specialization_code VARCHAR(50),
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),

    INDEX idx_spec_faculty (faculty_id),
    UNIQUE(faculty_id, specialization_code)
);
```

### 3. Customer Tables (CRITICAL UPDATE)

#### customers
```sql
-- Customers are separate from users
-- A customer is someone who purchases services/products
-- They may or may not have a user account
CREATE TABLE customers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- User account (optional - customers can exist without login)
    user_id UUID UNIQUE REFERENCES users(id) ON DELETE SET NULL,

    -- Customer Information
    customer_number VARCHAR(50) UNIQUE NOT NULL, -- e.g., CUST-00001
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email VARCHAR(255),
    phone VARCHAR(50),
    date_of_birth DATE,
    gender VARCHAR(20),

    -- Geographic Information
    country_id INTEGER REFERENCES countries(id),
    region_1_id INTEGER REFERENCES regions(id), -- Primary region (e.g., Western)
    region_2_id INTEGER REFERENCES regions(id), -- Secondary region (e.g., Kampala District)
    city VARCHAR(100),
    address TEXT,
    postal_code VARCHAR(20),
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),

    -- Educational/Organizational Affiliation
    school_id INTEGER REFERENCES schools(id),
    faculty_id INTEGER REFERENCES school_faculties(id),
    specialization_id INTEGER REFERENCES specializations(id),
    student_id VARCHAR(100), -- Their student/employee ID
    enrollment_year INTEGER,
    graduation_year INTEGER,

    -- Referral Information (Multi-level tracking)
    referred_by_agent_id UUID REFERENCES agents(id), -- Direct referrer (Line 1)
    parent_agent_id UUID REFERENCES agents(id), -- Their parent agent
    referral_path TEXT, -- Full path: agent1 > agent2 > agent3
    referral_level INTEGER, -- How many levels deep in the chain

    -- Customer Categorization
    customer_type VARCHAR(50), -- individual, student, corporate, government
    customer_segment VARCHAR(50), -- vip, regular, new

    -- Payment & Status
    payment_status VARCHAR(50), -- active, inactive, suspended, defaulted
    credit_limit DECIMAL(10, 2),
    outstanding_balance DECIMAL(10, 2) DEFAULT 0,
    total_lifetime_value DECIMAL(12, 2) DEFAULT 0,

    -- Geographic Coordinates (from your diagram)
    longitude_precise DECIMAL(11, 8), -- Your "longitude" field
    imel_code VARCHAR(50), -- Your "iMel Code" field
    ratebreach VARCHAR(50), -- Your "Ratebreach" field

    -- Status
    is_active BOOLEAN DEFAULT TRUE,
    registration_source VARCHAR(50), -- website, referral, walk-in, event

    -- Metadata
    notes TEXT,
    metadata JSONB,

    -- Timestamps
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    last_purchase_at TIMESTAMP,

    -- Indexes
    INDEX idx_customers_number (customer_number),
    INDEX idx_customers_email (email),
    INDEX idx_customers_phone (phone),
    INDEX idx_customers_agent (referred_by_agent_id),
    INDEX idx_customers_school (school_id),
    INDEX idx_customers_faculty (faculty_id),
    INDEX idx_customers_region1 (region_1_id),
    INDEX idx_customers_region2 (region_2_id),
    INDEX idx_customers_status (payment_status),
    INDEX idx_customers_type (customer_type)
);
```

#### customer_agents
```sql
-- Many-to-many relationship: Customers can have multiple agents
-- (e.g., introduced by one agent, serviced by another)
CREATE TABLE customer_agents (
    id SERIAL PRIMARY KEY,
    customer_id UUID REFERENCES customers(id) ON DELETE CASCADE,
    agent_id UUID REFERENCES agents(id) ON DELETE CASCADE,

    -- Relationship type
    relationship_type VARCHAR(50), -- referrer, account_manager, line_3, line_4
    agent_level INTEGER, -- Which level agent this is (1, 2, 3, 4)

    -- Revenue tracking
    revenue_generated DECIMAL(12, 2) DEFAULT 0,
    commission_earned DECIMAL(10, 2) DEFAULT 0,

    -- Status
    is_primary BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,

    -- Timestamps
    established_at TIMESTAMP DEFAULT NOW(),
    ended_at TIMESTAMP,

    UNIQUE(customer_id, agent_id, relationship_type),

    INDEX idx_cust_agents_customer (customer_id),
    INDEX idx_cust_agents_agent (agent_id),
    INDEX idx_cust_agents_type (relationship_type)
);
```

#### customer_satisfaction
```sql
-- Customer satisfaction tracking (from your dSatisfaction table)
CREATE TABLE customer_satisfaction (
    id SERIAL PRIMARY KEY,
    customer_id UUID REFERENCES customers(id) ON DELETE CASCADE,
    transaction_id UUID REFERENCES transactions(id),

    -- Satisfaction metrics
    satisfaction_level INTEGER, -- 1-5 scale
    service_quality INTEGER,
    value_for_money INTEGER,
    would_recommend BOOLEAN,

    -- Feedback
    feedback_text TEXT,
    feedback_category VARCHAR(50), -- complaint, praise, suggestion

    -- Response
    responded_by UUID REFERENCES users(id),
    responded_at TIMESTAMP,
    response_text TEXT,

    -- Status
    status VARCHAR(20), -- pending, acknowledged, resolved, closed

    created_at TIMESTAMP DEFAULT NOW(),

    INDEX idx_satisfaction_customer (customer_id),
    INDEX idx_satisfaction_level (satisfaction_level),
    INDEX idx_satisfaction_status (status)
);
```

### 4. Testimonials

#### testimonials
```sql
CREATE TABLE testimonials (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID REFERENCES customers(id) ON DELETE CASCADE,

    -- Testimonial content
    title VARCHAR(255),
    content TEXT NOT NULL,
    rating INTEGER, -- 1-5 stars

    -- Customer information (cached for display)
    customer_name VARCHAR(255) NOT NULL,
    customer_title VARCHAR(255), -- e.g., "Student, Makerere University"
    customer_avatar_url VARCHAR(500),

    -- Product/Service reviewed
    product_id UUID REFERENCES products(id),
    course_name VARCHAR(255), -- Which course/service they're reviewing

    -- Display settings
    is_featured BOOLEAN DEFAULT FALSE,
    display_order INTEGER DEFAULT 0,
    show_on_homepage BOOLEAN DEFAULT FALSE,
    is_verified BOOLEAN DEFAULT FALSE, -- Admin verified it's legitimate

    -- Status
    status VARCHAR(20) DEFAULT 'pending', -- pending, approved, rejected
    approved_by UUID REFERENCES users(id),
    approved_at TIMESTAMP,
    rejection_reason TEXT,

    -- Video testimonial (optional)
    video_url VARCHAR(500),
    video_thumbnail_url VARCHAR(500),

    -- Metadata
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    INDEX idx_testimonials_customer (customer_id),
    INDEX idx_testimonials_status (status),
    INDEX idx_testimonials_featured (is_featured) WHERE is_featured = TRUE,
    INDEX idx_testimonials_rating (rating)
);
```

### 5. Updated Transactions Table

#### transactions (UPDATED)
```sql
CREATE TABLE transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transaction_number VARCHAR(50) UNIQUE NOT NULL,

    -- IMPORTANT: Link to CUSTOMER, not just user
    customer_id UUID REFERENCES customers(id), -- ✅ NEW
    user_id UUID REFERENCES users(id), -- Login account (if exists)
    subscription_id UUID REFERENCES subscriptions(id),
    product_id UUID REFERENCES products(id),

    -- School tracking (from your dSchools table)
    school_id INTEGER REFERENCES schools(id),
    faculty_id INTEGER REFERENCES school_faculties(id),
    department VARCHAR(255), -- Your "Department" field
    location_collected VARCHAR(255), -- Your "Location" field
    date_collected TIMESTAMP, -- Your "DateCollected" field
    collection_comment TEXT, -- Your "Comment" field

    -- Transaction Details
    transaction_type VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL,

    -- Amounts
    currency VARCHAR(3) DEFAULT 'USD',
    subtotal DECIMAL(10, 2) NOT NULL,
    tax_amount DECIMAL(10, 2) DEFAULT 0,
    discount_amount DECIMAL(10, 2) DEFAULT 0,
    total_amount DECIMAL(10, 2) NOT NULL,
    net_amount DECIMAL(10, 2) NOT NULL,

    -- Payment Information
    payment_method VARCHAR(50),
    payment_gateway VARCHAR(50),
    gateway_transaction_id VARCHAR(255),
    gateway_fee DECIMAL(10, 2),

    -- Invoice
    invoice_number VARCHAR(50),
    invoice_url VARCHAR(500),
    invoice_sent_at TIMESTAMP,

    -- Referral Information
    referred_by_agent_id UUID REFERENCES agents(id),
    referral_chain JSONB, -- [{agent_id, level, name}, ...]

    -- ✅ TRANSACTION-BASED COMMISSION RATES (Used for calculations)
    commission_level_1_rate DECIMAL(10, 4) DEFAULT 10.0000, -- 10%
    commission_level_2_rate DECIMAL(10, 4) DEFAULT 5.0000,  -- 5%
    commission_level_3_rate DECIMAL(10, 4) DEFAULT 2.0000,  -- 2%
    commission_level_4_rate DECIMAL(10, 4),
    commission_level_5_rate DECIMAL(10, 4),

    commission_config_source VARCHAR(50), -- 'agent_config', 'global_config', 'manual_override'
    commission_config_snapshot JSONB,

    -- Tracking
    ip_address INET,
    user_agent TEXT,
    referrer_url TEXT,
    utm_source VARCHAR(100),
    utm_medium VARCHAR(100),
    utm_campaign VARCHAR(100),

    -- Geographic
    country_id INTEGER REFERENCES countries(id),
    region_1_id INTEGER REFERENCES regions(id),
    region_2_id INTEGER REFERENCES regions(id),

    -- Job tracking (from your dJobTypes)
    job_type_id INTEGER REFERENCES job_types(id),
    job_status_id INTEGER REFERENCES job_status(id),

    -- QuickBooks Integration
    quickbooks_transaction_id VARCHAR(100),
    quickbooks_synced_at TIMESTAMP,
    quickbooks_sync_status VARCHAR(20),

    -- Advanced payment tracking
    advance_payment DECIMAL(10, 2) DEFAULT 0, -- Your "AdvancedPayment" field

    -- Metadata
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP,

    INDEX idx_trans_customer (customer_id),
    INDEX idx_trans_user (user_id),
    INDEX idx_trans_status (status),
    INDEX idx_trans_number (transaction_number),
    INDEX idx_trans_agent (referred_by_agent_id),
    INDEX idx_trans_school (school_id),
    INDEX idx_trans_region1 (region_1_id),
    INDEX idx_trans_created (created_at DESC)
);
```

### 6. Supporting Tables from Your Diagram

#### grades
```sql
-- Your dGrades table
CREATE TABLE grades (
    id SERIAL PRIMARY KEY,
    grade_name VARCHAR(50) NOT NULL,
    grade_level INTEGER,
    remark TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW()
);
```

#### job_types
```sql
-- Your dJobTypes table
CREATE TABLE job_types (
    id SERIAL PRIMARY KEY,
    job_type_code VARCHAR(50) UNIQUE NOT NULL,
    job_type_name VARCHAR(255) NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW()
);
```

#### job_status
```sql
-- Your dJob_Status table
CREATE TABLE job_status (
    id SERIAL PRIMARY KEY,
    status_code VARCHAR(50) UNIQUE NOT NULL,
    status_name VARCHAR(100) NOT NULL,
    description TEXT,
    sort_order INTEGER DEFAULT 0,
    is_collected BOOLEAN DEFAULT FALSE, -- Your "Collected" field
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW()
);
```

#### customer_payments
```sql
-- Your fCustomer_payments table
CREATE TABLE customer_payments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID REFERENCES customers(id) ON DELETE CASCADE,
    transaction_id UUID REFERENCES transactions(id),

    -- Payment details
    payment_amount DECIMAL(10, 2) NOT NULL,
    payment_date TIMESTAMP NOT NULL,
    payment_method VARCHAR(50),

    -- Payment allocation
    payment_amount_allocated DECIMAL(10, 2), -- How much applied to balance

    -- Reference
    payment_reference VARCHAR(255),

    created_at TIMESTAMP DEFAULT NOW(),

    INDEX idx_cust_payments_customer (customer_id),
    INDEX idx_cust_payments_transaction (transaction_id),
    INDEX idx_cust_payments_date (payment_date DESC)
);
```

---

## Key Relationships Summary

```
Countries
  └─ Regions (hierarchical)
       └─ Schools
            ├─ Faculties
            │    └─ Specializations
            └─ Customers
                 ├─ linked to School/Faculty/Specialization
                 ├─ linked to Agents (multi-level)
                 ├─ linked to Regions (Region 1, Region 2)
                 ├─ have Transactions
                 ├─ have Satisfaction records
                 └─ can provide Testimonials

Agents
  ├─ refer Customers
  ├─ have Commission configs
  ├─ earn Commissions from Transactions
  └─ receive Commission Payments

Transactions
  ├─ belong to Customer (REQUIRED)
  ├─ may have User account link (optional)
  ├─ store Commission rates (transaction-level)
  ├─ track School/Faculty
  ├─ track Geographic regions
  └─ generate Commissions for Agents
```

---

## Django Models Example

### models/customer.py
```python
from django.db import models
from django.contrib.auth import get_user_model
import uuid

User = get_user_model()

class Customer(models.Model):
    """
    Customers are separate from users.
    A customer is someone who purchases services/products.
    They may or may not have a user account.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Optional user account
    user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='customer_profile'
    )

    # Customer identification
    customer_number = models.CharField(max_length=50, unique=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(null=True, blank=True)
    phone = models.CharField(max_length=50, null=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=20, null=True, blank=True)

    # Geographic
    country = models.ForeignKey('Country', on_delete=models.SET_NULL, null=True)
    region_1 = models.ForeignKey(
        'Region',
        on_delete=models.SET_NULL,
        null=True,
        related_name='customers_region_1'
    )
    region_2 = models.ForeignKey(
        'Region',
        on_delete=models.SET_NULL,
        null=True,
        related_name='customers_region_2'
    )
    city = models.CharField(max_length=100, null=True, blank=True)
    address = models.TextField(null=True, blank=True)
    postal_code = models.CharField(max_length=20, null=True, blank=True)
    latitude = models.DecimalField(max_digits=10, decimal_places=8, null=True, blank=True)
    longitude = models.DecimalField(max_digits=11, decimal_places=8, null=True, blank=True)

    # Educational/Organizational affiliation
    school = models.ForeignKey('School', on_delete=models.SET_NULL, null=True, blank=True)
    faculty = models.ForeignKey('SchoolFaculty', on_delete=models.SET_NULL, null=True, blank=True)
    specialization = models.ForeignKey('Specialization', on_delete=models.SET_NULL, null=True, blank=True)
    student_id = models.CharField(max_length=100, null=True, blank=True)
    enrollment_year = models.IntegerField(null=True, blank=True)
    graduation_year = models.IntegerField(null=True, blank=True)

    # Referral information
    referred_by_agent = models.ForeignKey(
        'Agent',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='referred_customers'
    )
    parent_agent = models.ForeignKey(
        'Agent',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='indirect_customers'
    )
    referral_path = models.TextField(null=True, blank=True)
    referral_level = models.IntegerField(null=True, blank=True)

    # Customer categorization
    customer_type = models.CharField(max_length=50, null=True, blank=True)
    customer_segment = models.CharField(max_length=50, null=True, blank=True)

    # Payment & status
    payment_status = models.CharField(max_length=50, default='active')
    credit_limit = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    outstanding_balance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_lifetime_value = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    # Additional fields from your schema
    longitude_precise = models.DecimalField(max_digits=11, decimal_places=8, null=True, blank=True)
    imel_code = models.CharField(max_length=50, null=True, blank=True)
    ratebreach = models.CharField(max_length=50, null=True, blank=True)

    # Status
    is_active = models.BooleanField(default=True)
    registration_source = models.CharField(max_length=50, null=True, blank=True)

    # Metadata
    notes = models.TextField(null=True, blank=True)
    metadata = models.JSONField(null=True, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_purchase_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'customers'
        indexes = [
            models.Index(fields=['customer_number']),
            models.Index(fields=['email']),
            models.Index(fields=['phone']),
            models.Index(fields=['referred_by_agent']),
            models.Index(fields=['school']),
            models.Index(fields=['payment_status']),
        ]

    def __str__(self):
        return f"{self.customer_number} - {self.get_full_name()}"

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"

    def get_school_hierarchy(self):
        """Get full school → faculty → specialization path"""
        parts = []
        if self.school:
            parts.append(self.school.school_name)
        if self.faculty:
            parts.append(self.faculty.faculty_name)
        if self.specialization:
            parts.append(self.specialization.specialization_name)
        return " → ".join(parts) if parts else None

    def get_geographic_hierarchy(self):
        """Get full country → region 1 → region 2 → city path"""
        parts = []
        if self.country:
            parts.append(self.country.country_name)
        if self.region_1:
            parts.append(self.region_1.region_name)
        if self.region_2:
            parts.append(self.region_2.region_name)
        if self.city:
            parts.append(self.city)
        return " → ".join(parts) if parts else None
```

### models/testimonial.py
```python
from django.db import models
import uuid

class Testimonial(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    customer = models.ForeignKey('Customer', on_delete=models.CASCADE, related_name='testimonials')

    # Content
    title = models.CharField(max_length=255, null=True, blank=True)
    content = models.TextField()
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])

    # Customer info (cached for display)
    customer_name = models.CharField(max_length=255)
    customer_title = models.CharField(max_length=255, null=True, blank=True)
    customer_avatar_url = models.URLField(max_length=500, null=True, blank=True)

    # Product reviewed
    product = models.ForeignKey('Product', on_delete=models.SET_NULL, null=True, blank=True)
    course_name = models.CharField(max_length=255, null=True, blank=True)

    # Display settings
    is_featured = models.BooleanField(default=False)
    display_order = models.IntegerField(default=0)
    show_on_homepage = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)

    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    approved_by = models.ForeignKey('User', on_delete=models.SET_NULL, null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(null=True, blank=True)

    # Video (optional)
    video_url = models.URLField(max_length=500, null=True, blank=True)
    video_thumbnail_url = models.URLField(max_length=500, null=True, blank=True)

    # Metadata
    metadata = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'testimonials'
        ordering = ['-display_order', '-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['is_featured']),
            models.Index(fields=['rating']),
            models.Index(fields=['display_order']),
        ]

    def __str__(self):
        return f"{self.customer_name} - {self.rating}★"
```

---

## API Endpoints for New Features

### Customers
```
GET    /api/v1/customers/                    # List customers (admin)
GET    /api/v1/customers/:id                 # Customer details
POST   /api/v1/customers/                    # Create customer
PUT    /api/v1/customers/:id                 # Update customer
DELETE /api/v1/customers/:id                 # Delete customer
GET    /api/v1/customers/:id/transactions    # Customer transactions
GET    /api/v1/customers/:id/subscriptions   # Customer subscriptions
GET    /api/v1/customers/:id/agents          # Customer's agents
GET    /api/v1/customers/:id/satisfaction    # Satisfaction history
GET    /api/v1/customers/:id/testimonials    # Customer testimonials

# Search & Filter
GET    /api/v1/customers/search?q=john
GET    /api/v1/customers?school_id=123
GET    /api/v1/customers?region_1_id=456
GET    /api/v1/customers?faculty_id=789
GET    /api/v1/customers?agent_id=uuid
```

### Schools & Education
```
GET    /api/v1/schools/                      # List schools
POST   /api/v1/schools/                      # Create school (admin)
GET    /api/v1/schools/:id                   # School details
PUT    /api/v1/schools/:id                   # Update school
GET    /api/v1/schools/:id/faculties         # School faculties
GET    /api/v1/schools/:id/customers         # School customers
GET    /api/v1/schools/:id/stats             # School statistics

GET    /api/v1/faculties/                    # List faculties
GET    /api/v1/faculties/:id/specializations # Faculty specializations
GET    /api/v1/faculties/:id/customers       # Faculty customers

GET    /api/v1/specializations/:id/customers # Specialization customers
```

### Geographic
```
GET    /api/v1/countries/                    # List countries
GET    /api/v1/countries/:id/regions         # Country regions
GET    /api/v1/regions/                      # List regions
GET    /api/v1/regions/:id/customers         # Region customers
GET    /api/v1/regions/:id/stats             # Region statistics
```

### Testimonials
```
GET    /api/v1/testimonials/                 # List approved testimonials (public)
GET    /api/v1/testimonials/featured         # Featured testimonials
POST   /api/v1/testimonials/                 # Submit testimonial
GET    /api/v1/testimonials/:id              # Testimonial details

# Admin
GET    /api/v1/admin/testimonials/           # All testimonials (incl. pending)
PUT    /api/v1/admin/testimonials/:id/approve
PUT    /api/v1/admin/testimonials/:id/reject
PUT    /api/v1/admin/testimonials/:id/feature
```

### Branding & Theme
```
GET    /api/v1/branding/                     # Get branding config (public)
PUT    /api/v1/admin/branding/               # Update branding (admin)
GET    /api/v1/branding/theme                # Get theme colors
GET    /api/v1/branding/logo                 # Get logo URLs
```

---

## Reports with New Data

### Customer Analytics (Enhanced)
- Customers by School/University
- Customers by Faculty/Department
- Customers by Specialization
- Customers by Region (hierarchical)
- Student enrollment trends
- Geographic distribution maps
- School penetration analysis

### Agent Performance (Enhanced)
- Top performing schools/universities
- Geographic coverage by agent
- Customer acquisition by education level
- Regional performance breakdown

### Business Intelligence (Enhanced)
- Market penetration by institution
- Revenue by school/faculty
- Popular programs by university
- Geographic revenue distribution
- Educational segment analysis

---

## Frontend Components

### Testimonials Section
```typescript
// components/Testimonials.tsx
import { Star } from 'lucide-react';

interface Testimonial {
  id: string;
  customer_name: string;
  customer_title: string;
  customer_avatar_url: string;
  content: string;
  rating: number;
  course_name: string;
  created_at: string;
}

export function TestimonialsSection() {
  const [testimonials, setTestimonials] = useState<Testimonial[]>([]);

  useEffect(() => {
    fetch('/api/v1/testimonials/featured')
      .then(res => res.json())
      .then(data => setTestimonials(data));
  }, []);

  return (
    <section className="py-16 bg-gray-50">
      <div className="container mx-auto px-4">
        <h2 className="text-3xl font-bold text-center mb-12">
          What Our Customers Say
        </h2>

        <div className="grid md:grid-cols-3 gap-8">
          {testimonials.map(testimonial => (
            <div key={testimonial.id} className="bg-white p-6 rounded-lg shadow">
              <div className="flex items-center mb-4">
                {[...Array(5)].map((_, i) => (
                  <Star
                    key={i}
                    className={i < testimonial.rating ? 'fill-yellow-400 text-yellow-400' : 'text-gray-300'}
                    size={20}
                  />
                ))}
              </div>

              <p className="text-gray-700 mb-4">{testimonial.content}</p>

              <div className="flex items-center">
                <img
                  src={testimonial.customer_avatar_url || '/default-avatar.png'}
                  alt={testimonial.customer_name}
                  className="w-12 h-12 rounded-full mr-4"
                />
                <div>
                  <p className="font-semibold">{testimonial.customer_name}</p>
                  <p className="text-sm text-gray-600">{testimonial.customer_title}</p>
                  <p className="text-xs text-gray-500">{testimonial.course_name}</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
```

### Customer School Hierarchy Selector
```typescript
// components/SchoolHierarchySelector.tsx
export function SchoolHierarchySelector() {
  const [schools, setSchools] = useState([]);
  const [faculties, setFaculties] = useState([]);
  const [specializations, setSpecializations] = useState([]);

  const [selectedSchool, setSelectedSchool] = useState('');
  const [selectedFaculty, setSelectedFaculty] = useState('');

  // Load schools on mount
  useEffect(() => {
    fetch('/api/v1/schools/')
      .then(res => res.json())
      .then(data => setSchools(data));
  }, []);

  // Load faculties when school selected
  useEffect(() => {
    if (selectedSchool) {
      fetch(`/api/v1/schools/${selectedSchool}/faculties`)
        .then(res => res.json())
        .then(data => setFaculties(data));
    }
  }, [selectedSchool]);

  // Load specializations when faculty selected
  useEffect(() => {
    if (selectedFaculty) {
      fetch(`/api/v1/faculties/${selectedFaculty}/specializations`)
        .then(res => res.json())
        .then(data => setSpecializations(data));
    }
  }, [selectedFaculty]);

  return (
    <div className="space-y-4">
      <div>
        <label>School/University</label>
        <select
          value={selectedSchool}
          onChange={(e) => setSelectedSchool(e.target.value)}
          className="w-full border rounded px-3 py-2"
        >
          <option value="">Select School</option>
          {schools.map(school => (
            <option key={school.id} value={school.id}>
              {school.school_name}
            </option>
          ))}
        </select>
      </div>

      {selectedSchool && (
        <div>
          <label>Faculty/Department</label>
          <select
            value={selectedFaculty}
            onChange={(e) => setSelectedFaculty(e.target.value)}
            className="w-full border rounded px-3 py-2"
          >
            <option value="">Select Faculty</option>
            {faculties.map(faculty => (
              <option key={faculty.id} value={faculty.id}>
                {faculty.faculty_name}
              </option>
            ))}
          </select>
        </div>
      )}

      {selectedFaculty && (
        <div>
          <label>Specialization</label>
          <select className="w-full border rounded px-3 py-2">
            <option value="">Select Specialization</option>
            {specializations.map(spec => (
              <option key={spec.id} value={spec.id}>
                {spec.specialization_name}
              </option>
            ))}
          </select>
        </div>
      )}
    </div>
  );
}
```

---

## Summary of Changes

### ✅ Added:
1. **Customers Table** - Separate from users, comprehensive tracking
2. **Schools Hierarchy** - Schools → Faculties → Specializations
3. **Geographic Hierarchy** - Countries → Regions (hierarchical)
4. **Testimonials** - Full testimonial management system
5. **Customer-Agent Relationships** - Multi-level tracking
6. **Satisfaction Tracking** - Customer feedback system
7. **Centralized Branding** - Dynamic theme configuration
8. **Additional Tables** - Grades, Job Types, Job Status, Customer Payments

### ✅ Default Configuration:
- Company: ReAnalytics & Consulting
- Commission: L1=10%, L2=5%, L3=2%
- Min Payout: $10
- Payment Frequency: Weekly
- Colors: Blue (#3b4cca), Yellow (#f9ed32), Pink (#ff1f8f), Green (#00d084)

### ✅ Key Features:
- Customers can exist without user accounts
- Track customers from university → faculty → specialization
- Geographic tracking (Region 1, Region 2)
- Multi-agent relationships per customer
- Testimonials with approval workflow
- All branding centrally managed

Ready to proceed with implementation! 🚀
