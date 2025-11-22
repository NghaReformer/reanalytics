# ReAnalytics & Consulting API Documentation

## Overview

The ReAnalytics & Consulting API provides a comprehensive platform for managing a multi-level referral marketing system with subscription billing, commission tracking, and payment processing.

**Version:** 1.0.0
**Base URL (Development):** `http://localhost:8000`
**Base URL (Production):** `https://api.reanalytics.com`

## Interactive Documentation

The API provides two interactive documentation interfaces:

- **Swagger UI:** [http://localhost:8000/api/docs/](http://localhost:8000/api/docs/)
  - Interactive API exploration
  - Try out endpoints directly from the browser
  - View request/response schemas
  - Test authentication

- **ReDoc:** [http://localhost:8000/api/redoc/](http://localhost:8000/api/redoc/)
  - Clean, three-panel documentation
  - Better for reading and reference
  - Export-friendly format

## Authentication

### JWT (JSON Web Tokens)

The API uses JWT for authentication. Tokens are required for most endpoints.

#### 1. Obtaining Tokens

**Endpoint:** `POST /api/v1/auth/login/`

**Request:**
```json
{
  "email": "user@example.com",
  "password": "SecurePassword123!"
}
```

**Response:**
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGci...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGci...",
  "user": {
    "id": "123e4567-e89b-12d3-a456-426614174000",
    "email": "user@example.com",
    "first_name": "John",
    "last_name": "Doe",
    "roles": ["agent", "customer"]
  }
}
```

**Token Lifetimes:**
- Access Token: 60 minutes
- Refresh Token: 7 days

#### 2. Using Access Tokens

Include the access token in the Authorization header for all authenticated requests:

```
Authorization: Bearer <access_token>
```

**Example with cURL:**
```bash
curl -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGci..." \
  http://localhost:8000/api/v1/agents/me/
```

**Example with Python:**
```python
import requests

headers = {
    'Authorization': 'Bearer eyJ0eXAiOiJKV1QiLCJhbGci...',
    'Content-Type': 'application/json'
}

response = requests.get('http://localhost:8000/api/v1/agents/me/', headers=headers)
data = response.json()
```

**Example with JavaScript:**
```javascript
const response = await fetch('http://localhost:8000/api/v1/agents/me/', {
  headers: {
    'Authorization': 'Bearer eyJ0eXAiOiJKV1QiLCJhbGci...',
    'Content-Type': 'application/json'
  }
});
const data = await response.json();
```

#### 3. Refreshing Tokens

**Endpoint:** `POST /api/v1/auth/refresh/`

**Request:**
```json
{
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGci..."
}
```

**Response:**
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGci...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGci..."
}
```

#### 4. Logging Out

**Endpoint:** `POST /api/v1/auth/users/logout/`

**Request:**
```json
{
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGci..."
}
```

This blacklists the refresh token so it cannot be used to obtain new access tokens.

## Rate Limiting

API requests are rate limited to prevent abuse:

| Type | Limit |
|------|-------|
| Authenticated requests | 1000 requests/hour |
| Unauthenticated requests | 100 requests/hour |
| Login attempts | 5 per 5 minutes per IP |
| Registration | 5 per minute per IP, 10 per hour per IP |
| Password changes | 3 per hour per user |

**Rate Limit Headers:**
```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1640995200
```

## Pagination

List endpoints return paginated results:

**Query Parameters:**
- `page`: Page number (default: 1)
- `page_size`: Items per page (default: 50, max: 100)

**Response Format:**
```json
{
  "count": 150,
  "next": "http://api.example.com/api/v1/agents/?page=2",
  "previous": null,
  "results": [...]
}
```

**Example:**
```bash
GET /api/v1/agents/?page=2&page_size=25
```

## Filtering

Many list endpoints support filtering via query parameters:

**Common Filters:**
- `search`: Full-text search across relevant fields
- `ordering`: Sort results (prefix with `-` for descending)
- `status`: Filter by status
- `created_at`: Date range filtering
- Model-specific filters (see endpoint documentation)

**Examples:**
```bash
# Search agents by name
GET /api/v1/agents/?search=john

# Filter by status
GET /api/v1/agents/?status=active

# Sort by creation date (newest first)
GET /api/v1/agents/?ordering=-created_at

# Combine filters
GET /api/v1/agents/?status=active&tier_level=gold&ordering=-created_at
```

## Error Handling

### Error Response Format

All errors follow a consistent format:

```json
{
  "detail": "Error message"
}
```

Or for validation errors:

```json
{
  "email": ["This field is required."],
  "password": ["This field is required."]
}
```

### HTTP Status Codes

| Code | Meaning | Description |
|------|---------|-------------|
| 200 | OK | Request successful |
| 201 | Created | Resource created successfully |
| 204 | No Content | Request successful, no response body |
| 400 | Bad Request | Invalid input data |
| 401 | Unauthorized | Missing or invalid authentication |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource does not exist |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Server error |

## API Endpoints Overview

### Authentication & Users

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/api/v1/auth/login/` | User login | No |
| POST | `/api/v1/auth/refresh/` | Refresh access token | No |
| POST | `/api/v1/auth/users/` | Register new user | No |
| GET | `/api/v1/auth/users/` | List users | Admin |
| GET | `/api/v1/auth/users/{id}/` | Get user details | Yes |
| GET | `/api/v1/auth/users/me/` | Get current user | Yes |
| PATCH | `/api/v1/auth/users/{id}/` | Update user | Yes |
| POST | `/api/v1/auth/users/change-password/` | Change password | Yes |
| POST | `/api/v1/auth/users/logout/` | Logout | Yes |

### Agents

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/api/v1/agents/` | List agents | Yes |
| POST | `/api/v1/agents/` | Create agent | Yes |
| GET | `/api/v1/agents/{id}/` | Get agent details | Yes |
| GET | `/api/v1/agents/me/` | Get current agent profile | Yes |
| GET | `/api/v1/agents/dashboard/` | Get agent dashboard | Yes |
| PATCH | `/api/v1/agents/{id}/` | Update agent | Yes |
| POST | `/api/v1/agents/{id}/approve/` | Approve agent | Admin |
| POST | `/api/v1/agents/{id}/reject/` | Reject agent | Admin |
| POST | `/api/v1/agents/{id}/suspend/` | Suspend agent | Admin |
| GET | `/api/v1/agents/{id}/downline/` | Get agent's downline | Yes |
| GET | `/api/v1/agents/{id}/upline/` | Get agent's upline | Yes |

### Customers

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/api/v1/customers/` | List customers | Yes |
| POST | `/api/v1/customers/` | Create customer | Yes |
| GET | `/api/v1/customers/{id}/` | Get customer details | Yes |
| PATCH | `/api/v1/customers/{id}/` | Update customer | Yes |
| DELETE | `/api/v1/customers/{id}/` | Delete customer | Admin |

### Products & Subscriptions

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/api/v1/products/` | List products | No |
| GET | `/api/v1/products/{id}/` | Get product details | No |
| POST | `/api/v1/products/` | Create product | Admin |
| GET | `/api/v1/subscriptions/` | List subscriptions | Yes |
| POST | `/api/v1/subscriptions/` | Create subscription | Yes |
| GET | `/api/v1/subscriptions/{id}/` | Get subscription details | Yes |
| POST | `/api/v1/subscriptions/{id}/cancel/` | Cancel subscription | Yes |

### Transactions

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/api/v1/transactions/` | List transactions | Yes |
| POST | `/api/v1/transactions/` | Create transaction | Yes |
| GET | `/api/v1/transactions/{id}/` | Get transaction details | Yes |
| POST | `/api/v1/transactions/{id}/refund/` | Refund transaction | Admin |

### Commissions

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/api/v1/commissions/` | List commissions | Yes |
| GET | `/api/v1/commissions/{id}/` | Get commission details | Yes |
| POST | `/api/v1/commissions/{id}/approve/` | Approve commission | Admin |
| POST | `/api/v1/commissions/{id}/mark-paid/` | Mark commission as paid | Admin |

### Payments

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/api/v1/payments/stripe/webhook/` | Stripe webhook handler | No (signature) |
| POST | `/api/v1/payments/paypal/webhook/` | PayPal webhook handler | No (signature) |
| GET | `/api/v1/payments/` | List payments | Yes |
| GET | `/api/v1/payments/{id}/` | Get payment details | Yes |

### Reports

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/api/v1/reports/sales/` | Sales report | Yes |
| GET | `/api/v1/reports/commissions/` | Commission report | Yes |
| GET | `/api/v1/reports/agent-performance/` | Agent performance report | Yes |

## Common Use Cases

### 1. User Registration and Login

```bash
# Register new user
curl -X POST http://localhost:8000/api/v1/auth/users/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "newuser@example.com",
    "password": "SecurePass123!",
    "password_confirm": "SecurePass123!",
    "first_name": "Jane",
    "last_name": "Doe",
    "phone": "+1234567890"
  }'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "newuser@example.com",
    "password": "SecurePass123!"
  }'
```

### 2. Create Agent Profile

```bash
curl -X POST http://localhost:8000/api/v1/agents/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "user": "<user_id>",
    "phone": "+1234567890",
    "country": "<country_id>",
    "business_name": "My Agency"
  }'
```

### 3. View Agent Dashboard

```bash
curl -X GET http://localhost:8000/api/v1/agents/dashboard/ \
  -H "Authorization: Bearer <access_token>"
```

### 4. Create Subscription

```bash
curl -X POST http://localhost:8000/api/v1/subscriptions/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "customer": "<customer_id>",
    "product": "<product_id>",
    "billing_cycle": "monthly",
    "start_date": "2025-01-01"
  }'
```

### 5. Track Commissions

```bash
# Get agent commissions
curl -X GET http://localhost:8000/api/v1/commissions/?agent=<agent_id> \
  -H "Authorization: Bearer <access_token>"

# Filter by status
curl -X GET "http://localhost:8000/api/v1/commissions/?status=pending" \
  -H "Authorization: Bearer <access_token>"
```

## Webhooks

### Stripe Webhook

**Endpoint:** `POST /api/v1/payments/stripe/webhook/`

**Events Handled:**
- `payment_intent.succeeded`
- `payment_intent.payment_failed`
- `customer.subscription.created`
- `customer.subscription.updated`
- `customer.subscription.deleted`
- `invoice.payment_succeeded`
- `invoice.payment_failed`

**Configuration:**
1. Set webhook URL in Stripe Dashboard
2. Add webhook secret to environment: `STRIPE_WEBHOOK_SECRET`
3. Stripe will send events automatically

### PayPal Webhook

**Endpoint:** `POST /api/v1/payments/paypal/webhook/`

**Events Handled:**
- `PAYMENT.SALE.COMPLETED`
- `PAYMENT.SALE.REFUNDED`
- `BILLING.SUBSCRIPTION.CREATED`
- `BILLING.SUBSCRIPTION.CANCELLED`

## Schema Export

Generate OpenAPI schema:

```bash
python manage.py generate_api_schema --output openapi-schema.json
```

Or YAML format:

```bash
python manage.py generate_api_schema --format yaml --output openapi-schema.yaml
```

## Postman Collection

Generate Postman collection from schema:

```bash
python scripts/generate_postman_collection.py
```

Import the generated `postman_collection.json` into Postman.

## SDK Examples

### Python

```python
import requests

class ReAnalyticsAPI:
    def __init__(self, base_url, email, password):
        self.base_url = base_url
        self.session = requests.Session()
        self.login(email, password)

    def login(self, email, password):
        """Authenticate and store tokens"""
        response = self.session.post(
            f'{self.base_url}/api/v1/auth/login/',
            json={'email': email, 'password': password}
        )
        data = response.json()
        self.access_token = data['access']
        self.refresh_token = data['refresh']
        self.session.headers.update({
            'Authorization': f'Bearer {self.access_token}'
        })

    def get_agents(self, **filters):
        """List agents with optional filters"""
        response = self.session.get(
            f'{self.base_url}/api/v1/agents/',
            params=filters
        )
        return response.json()

    def get_dashboard(self):
        """Get current agent dashboard"""
        response = self.session.get(
            f'{self.base_url}/api/v1/agents/dashboard/'
        )
        return response.json()

# Usage
api = ReAnalyticsAPI('http://localhost:8000', 'user@example.com', 'password')
dashboard = api.get_dashboard()
print(f"Total Commission: ${dashboard['stats']['total_commissions_earned']}")
```

### JavaScript (Node.js)

```javascript
const axios = require('axios');

class ReAnalyticsAPI {
  constructor(baseURL) {
    this.baseURL = baseURL;
    this.client = axios.create({ baseURL });
  }

  async login(email, password) {
    const response = await this.client.post('/api/v1/auth/login/', {
      email,
      password
    });
    this.accessToken = response.data.access;
    this.refreshToken = response.data.refresh;
    this.client.defaults.headers.common['Authorization'] = `Bearer ${this.accessToken}`;
    return response.data;
  }

  async getAgents(filters = {}) {
    const response = await this.client.get('/api/v1/agents/', { params: filters });
    return response.data;
  }

  async getDashboard() {
    const response = await this.client.get('/api/v1/agents/dashboard/');
    return response.data;
  }
}

// Usage
const api = new ReAnalyticsAPI('http://localhost:8000');
await api.login('user@example.com', 'password');
const dashboard = await api.getDashboard();
console.log(`Total Commission: $${dashboard.stats.total_commissions_earned}`);
```

## Support

For API support and questions:
- **Documentation:** [http://localhost:8000/api/docs/](http://localhost:8000/api/docs/)
- **Email:** api-support@reanalytics.com
- **GitHub Issues:** [github.com/reanalytics/api/issues](https://github.com/reanalytics/api/issues)

## Changelog

### Version 1.0.0 (2025-01-21)
- Initial API release
- JWT authentication
- Multi-level agent referral system
- Subscription billing
- Commission tracking
- Payment processing (Stripe, PayPal)
- QuickBooks integration
- Comprehensive audit logging
