# ReAnalytics API Quick Reference

## Base URL
```
http://localhost:8000/api/v1
```

## Authentication

### Register
```http
POST /auth/users/
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "StrongPass123!",
  "password_confirm": "StrongPass123!",
  "first_name": "John",
  "last_name": "Doe"
}
```

### Login
```http
POST /auth/login/
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "StrongPass123!"
}

Response:
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "user": {
    "id": "uuid",
    "email": "user@example.com",
    "first_name": "John",
    "last_name": "Doe",
    "roles": ["customer"]
  }
}
```

### Refresh Token
```http
POST /auth/token/refresh/
Content-Type: application/json

{
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

### Get Current User
```http
GET /auth/users/me/
Authorization: Bearer {access_token}
```

## Customer Management

### List Customers
```http
GET /customers/customers/
Authorization: Bearer {access_token}

Query Parameters:
- customer_type: individual|student|corporate|government
- payment_status: active|inactive|suspended|defaulted
- is_active: true|false
- search: {search_term}
- ordering: created_at|-created_at|total_lifetime_value
```

### Create Customer
```http
POST /customers/customers/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "first_name": "Jane",
  "last_name": "Smith",
  "email": "jane@example.com",
  "phone": "+1234567890",
  "customer_type": "individual",
  "referred_by_agent": "{agent_uuid}"
}
```

### Customer Apply to Become Agent
```http
POST /customers/customers/{customer_id}/apply-to-become-agent/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "notes": "I want to become an agent to refer other students"
}
```

### Approve Agent Application (Admin)
```http
POST /customers/customers/{customer_id}/approve-agent-application/
Authorization: Bearer {admin_access_token}
```

### Convert Customer to Agent (Admin)
```http
POST /customers/customers/{customer_id}/convert-to-agent/
Authorization: Bearer {admin_access_token}
Content-Type: application/json

{
  "agent_code": "AGT-CUSTOM"  // Optional
}
```

## Agent Management

### Agent Dashboard
```http
GET /agents/agents/dashboard/
Authorization: Bearer {agent_access_token}

Response:
{
  "agent": {...},
  "stats": {
    "total_customers": 15,
    "active_customers": 12,
    "total_transactions": 45,
    "total_revenue": 12500.00,
    "total_commissions_earned": 1250.00,
    "total_commissions_paid": 800.00,
    "pending_commissions": 450.00,
    "commission_balance": 450.00,
    "total_downline_agents": 3
  },
  "recent_customers": [...],
  "recent_transactions": [...],
  "recent_commissions": [...],
  "downline_agents": [...]
}
```

### Generate Referral Link
```http
GET /agents/agents/{agent_id}/generate-referral-link/
Authorization: Bearer {agent_access_token}

Response:
{
  "referral_link": "http://localhost:8000/ref/john-doe",
  "referral_slug": "john-doe",
  "agent_code": "AGT-12345"
}
```

### Get Downline Agents
```http
GET /agents/agents/{agent_id}/downline/
Authorization: Bearer {agent_access_token}
```

### Approve Agent (Admin)
```http
POST /agents/agents/{agent_id}/approve/
Authorization: Bearer {admin_access_token}
```

## Transaction Management

### Create Transaction
```http
POST /transactions/transactions/
Authorization: Bearer {admin_access_token}
Content-Type: application/json

{
  "customer": "{customer_uuid}",
  "transaction_type": "subscription_charge",
  "status": "pending",
  "currency": "USD",
  "subtotal": 100.00,
  "tax_amount": 10.00,
  "discount_amount": 0.00,
  "total_amount": 110.00,
  "net_amount": 110.00,
  "payment_method": "stripe",
  "referred_by_agent": "{agent_uuid}"
}

// IMPORTANT: Commission rates are auto-populated from config!
```

### Complete Transaction
```http
POST /transactions/transactions/{transaction_id}/complete/
Authorization: Bearer {admin_access_token}
```

### Calculate Commissions
```http
POST /transactions/transactions/{transaction_id}/calculate-commissions/
Authorization: Bearer {admin_access_token}

Response:
{
  "transaction_id": "uuid",
  "commissions": [
    {
      "agent": "uuid",
      "agent_code": "AGT-12345",
      "level": 1,
      "commission_rate": 10.0000,
      "commission_amount": 11.00,
      "currency": "USD",
      "status": "pending"
    },
    ...
  ],
  "total_commission_amount": 18.70
}
```

### Transaction Statistics
```http
GET /transactions/transactions/stats/
Authorization: Bearer {access_token}

Response:
{
  "total_transactions": 150,
  "completed_transactions": 120,
  "pending_transactions": 25,
  "failed_transactions": 3,
  "refunded_transactions": 2,
  "total_revenue": 125000.00,
  "total_net_revenue": 115000.00,
  "by_type": {...},
  "by_payment_method": {...},
  "by_status": {...}
}
```

## Commission Management

### My Earnings (Agent)
```http
GET /commissions/commissions/my-earnings/
Authorization: Bearer {agent_access_token}

Response:
{
  "agent_id": "uuid",
  "total_earned": 1250.00,
  "total_paid": 800.00,
  "total_pending": 450.00,
  "balance": 450.00,
  "by_status": {
    "pending": 5,
    "approved": 3,
    "paid": 12
  },
  "by_level": {
    "1": 800.00,
    "2": 350.00,
    "3": 100.00
  }
}
```

### Approve Commission (Admin)
```http
POST /commissions/commissions/{commission_id}/approve/
Authorization: Bearer {admin_access_token}
```

### Approve Batch (Admin)
```http
POST /commissions/commissions/approve-batch/
Authorization: Bearer {admin_access_token}
Content-Type: application/json

{
  "commission_ids": ["uuid1", "uuid2", "uuid3"]
}
```

### Create Payment (Admin)
```http
POST /commissions/commission-payments/
Authorization: Bearer {admin_access_token}
Content-Type: application/json

{
  "agent": "{agent_uuid}",
  "currency": "USD",
  "payment_method": "bank_transfer",
  "commission_ids": ["uuid1", "uuid2", "uuid3"],
  "notes": "Payment for October 2025"
}
```

### Complete Payment (Admin)
```http
POST /commissions/commission-payments/{payment_id}/complete/
Authorization: Bearer {admin_access_token}
```

### Get Commission Configuration
```http
GET /core/config/commission-rates/
// No authentication required

Response:
{
  "level_1_rate": 10.0,
  "level_2_rate": 5.0,
  "level_3_rate": 2.0,
  "level_4_rate": null,
  "level_5_rate": null,
  "max_levels": 3,
  "minimum_payout": 10.00,
  "payout_frequency": "weekly"
}
```

## Product Management

### List Active Products
```http
GET /products/products/active/
// No authentication required

Response:
[
  {
    "id": "uuid",
    "name": "Python Programming Course",
    "slug": "python-programming-course",
    "description": "Learn Python from scratch",
    "product_type": "course",
    "category_name": "Programming",
    "thumbnail_url": "https://...",
    "current_price": {
      "amount": 99.99,
      "currency": "USD",
      "price_type": "one_time"
    }
  }
]
```

### Get Product Detail
```http
GET /products/products/{product_id}/
// No authentication required
```

## System Configuration

### Get Public Branding
```http
GET /core/branding/public/
// No authentication required

Response:
{
  "company_name": "ReAnalytics & Consulting",
  "tagline": "Your trusted partner",
  "primary_color": "#3b4cca",
  "secondary_color": "#f9ed32",
  "logo_url": "https://...",
  "contact_email": "info@reanalytics.com",
  ...
}
```

### Get Public Configuration
```http
GET /core/config/public/
// No authentication required

Response:
{
  "default_timezone": "UTC",
  "default_language": "en",
  "default_currency": "USD",
  "enable_referral_system": true,
  "trial_period_days": 14,
  ...
}
```

## Common Query Parameters

All list endpoints support:
- `?search={term}` - Full-text search
- `?ordering={field}` - Sort by field (prefix with `-` for descending)
- `?page={number}` - Pagination
- `?page_size={size}` - Items per page (max 100)

## HTTP Status Codes

- `200 OK` - Success
- `201 Created` - Resource created
- `400 Bad Request` - Validation error
- `401 Unauthorized` - Missing or invalid token
- `403 Forbidden` - Insufficient permissions
- `404 Not Found` - Resource not found
- `500 Internal Server Error` - Server error

## Error Response Format

```json
{
  "detail": "Error message",
  "field_name": ["Field-specific error"]
}
```

## Rate Limiting

- 60 requests per minute per user (default)
- Adjust in system configuration

## Pagination Response Format

```json
{
  "count": 150,
  "next": "http://localhost:8000/api/v1/customers/customers/?page=2",
  "previous": null,
  "results": [...]
}
```
