# API Testing Guide - ReAnalytics Backend

## ✅ All Issues Fixed!

The backend is now fully functional and ready for testing.

## What Was Fixed

1. **Swagger UI Server Configuration**: Updated SPECTACULAR_SETTINGS to include `http://localhost:7000` as the primary server
2. **Missing Database Tables**: Created and applied all migrations for the payments app (Stripe and PayPal models)
3. **Database Schema**: All 76 migrations successfully applied

## Quick Start

### 1. Start the Server

```bash
cd /mnt/d/scripts_path/reanalytics/backend

# Option A: Using the start script (Recommended)
./start_server.sh

# Option B: Manual start
source .venv/bin/activate
python manage.py runserver 7000 --noreload
```

The `--noreload` flag is important in WSL to avoid autoreload issues.

### 2. Access Swagger UI

Open your browser: **http://localhost:7000/api/docs/**

In the "Servers" dropdown at the top, select:
- ✅ **http://localhost:7000 - Local development server (port 7000)**

### 3. Login and Get Access Token

#### Step 1: Find the Login Endpoint
Scroll down to **Authentication** section and click on:
**POST /api/v1/auth/login/**

#### Step 2: Try it Out
1. Click "Try it out"
2. Enter your credentials:
```json
{
  "email": "ngha@reanalytics.com",
  "password": "94259603"
}
```
3. Click "Execute"

#### Step 3: Copy Access Token
You'll receive a response like:
```json
{
  "refresh": "eyJhbGci...",
  "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user": {
    "id": "54189779-c45a-4efa-9ec2-c201bce8ce87",
    "email": "ngha@reanalytics.com",
    "first_name": "Ngha",
    "last_name": "Ndze Mbuh",
    ...
  }
}
```

Copy the **`access`** token value (the long string starting with `eyJ...`)

### 4. Authorize All Requests

1. Click the **"Authorize"** button at the top of the Swagger UI
2. In the "Value" field, enter:
   ```
   Bearer <your-access-token>
   ```
   For example:
   ```
   Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoiYWNjZXNzIiwiZXhwIjoxNzYzNzkzNjE2...
   ```
3. Click "Authorize"
4. Click "Close"

Now you can test all authenticated endpoints!

### 5. Test an Authenticated Endpoint

Try the **GET /api/v1/auth/users/me/** endpoint:
1. Click on the endpoint
2. Click "Try it out"
3. Click "Execute"

You should see your user details returned successfully.

## Testing via cURL

### Login
```bash
curl -X POST http://localhost:7000/api/v1/auth/login/ \
  -H 'Content-Type: application/json' \
  -d '{
    "email": "ngha@reanalytics.com",
    "password": "94259603"
  }'
```

### Test Authenticated Endpoint
```bash
# Replace <ACCESS_TOKEN> with the token from login response
curl -X GET http://localhost:7000/api/v1/auth/users/me/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H 'Content-Type: application/json'
```

## Available Endpoints

### Authentication
- `POST /api/v1/auth/login/` - Login and get tokens
- `POST /api/v1/auth/refresh/` - Refresh access token
- `GET /api/v1/auth/users/me/` - Get current user details
- `POST /api/v1/auth/users/change_password/` - Change password
- `POST /api/v1/auth/users/logout/` - Logout

### Agents
- `GET /api/v1/agents/` - List all agents
- `POST /api/v1/agents/` - Create new agent
- `GET /api/v1/agents/{id}/` - Get agent details
- `GET /api/v1/agents/{id}/dashboard/` - Get agent dashboard
- `GET /api/v1/agents/{id}/downline/` - Get agent's downline

### Customers
- `GET /api/v1/customers/` - List all customers
- `POST /api/v1/customers/` - Create new customer
- `GET /api/v1/customers/{id}/` - Get customer details
- `GET /api/v1/customers/{id}/analytics/` - Get customer analytics

### Products
- `GET /api/v1/products/` - List all products
- `POST /api/v1/products/` - Create new product
- `GET /api/v1/products/{id}/` - Get product details
- `GET /api/v1/products/categories/` - List product categories

### Subscriptions
- `GET /api/v1/subscriptions/` - List all subscriptions
- `POST /api/v1/subscriptions/` - Create new subscription
- `GET /api/v1/subscriptions/{id}/` - Get subscription details
- `POST /api/v1/subscriptions/{id}/renew/` - Renew subscription
- `POST /api/v1/subscriptions/{id}/cancel/` - Cancel subscription

### Transactions
- `GET /api/v1/transactions/` - List all transactions
- `POST /api/v1/transactions/` - Create new transaction
- `GET /api/v1/transactions/{id}/` - Get transaction details
- `GET /api/v1/transactions/analytics/` - Get transaction analytics

### Commissions
- `GET /api/v1/commissions/` - List all commissions
- `GET /api/v1/commissions/{id}/` - Get commission details
- `POST /api/v1/commissions/{id}/approve/` - Approve commission
- `GET /api/v1/commissions/payments/` - List commission payments
- `POST /api/v1/commissions/payments/create/` - Create commission payment

### Payments (Stripe/PayPal)
- `GET /api/v1/payments/stripe/customers/` - List Stripe customers
- `GET /api/v1/payments/stripe/payments/` - List Stripe payments
- `GET /api/v1/payments/paypal/accounts/` - List PayPal accounts
- `GET /api/v1/payments/paypal/payments/` - List PayPal payments

### Reports
- `GET /api/v1/reports/sales/` - Sales report
- `GET /api/v1/reports/commissions/` - Commission report
- `GET /api/v1/reports/agents/` - Agent performance report
- `GET /api/v1/reports/export/` - Export reports

### QuickBooks Integration
- `GET /api/v1/quickbooks/auth/` - Start QuickBooks OAuth flow
- `GET /api/v1/quickbooks/sync/` - Sync data with QuickBooks

### Audit
- `GET /api/v1/audit/logs/` - List audit logs
- `GET /api/v1/audit/data-access/` - List data access logs
- `GET /api/v1/audit/analytics/` - Audit analytics

## Quick Access URLs

- **Swagger UI**: http://localhost:7000/api/docs/
- **ReDoc**: http://localhost:7000/api/redoc/
- **OpenAPI Schema**: http://localhost:7000/api/schema/
- **Admin Panel**: http://localhost:7000/admin/

## Superuser Credentials

- **Email**: ngha@reanalytics.com
- **Password**: 94259603

## Database Info

- **Database**: PostgreSQL
- **Database Name**: reanalytics
- **Host**: localhost:5432
- **User**: postgres
- **Total Migrations**: 76 applied successfully

## Troubleshooting

### Server Won't Start
```bash
# Kill any existing server processes
pkill -f "manage.py runserver"

# Start fresh
./start_server.sh
```

### Database Connection Issues
```bash
# Check PostgreSQL is running
sudo service postgresql status

# Restart if needed
sudo service postgresql restart
```

### Redis Connection Issues
```bash
# Check if Redis is running (in Docker)
docker ps | grep redis

# If using Docker Redis is fine, it's already running on localhost:6379
```

### Migrations Issues
```bash
# Check migration status
python manage.py showmigrations

# Run any pending migrations
python manage.py migrate
```

## Testing Checklist

- [x] Server starts successfully on port 7000
- [x] Swagger UI loads at http://localhost:7000/api/docs/
- [x] Server dropdown shows port 7000 as first option
- [x] Login endpoint works and returns access token
- [x] Authenticated endpoints work with Bearer token
- [x] All 76 migrations applied successfully
- [x] All database tables created (including payments app)

## Next Steps

You can now:
1. ✅ Test all API endpoints via Swagger UI
2. ✅ Create agents, customers, products, subscriptions
3. ✅ Process transactions and calculate commissions
4. ✅ Integrate with Stripe/PayPal for payments
5. ✅ Sync data with QuickBooks
6. ✅ Generate reports and analytics

Happy testing! 🚀
