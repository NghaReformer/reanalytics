# Stripe Integration - Quick Start Guide

Get up and running with Stripe payments in 5 minutes.

## Prerequisites

- Python virtual environment activated
- PostgreSQL running
- Redis running

## Step 1: Install Stripe Library (30 seconds)

```bash
cd /mnt/d/scripts_path/reanalytics/backend
source .venv/bin/activate
pip install stripe==7.7.0
```

## Step 2: Add Environment Variables (1 minute)

Get your test keys from: https://dashboard.stripe.com/test/apikeys

Add to `.env` file:

```bash
# Add these lines to your .env file
STRIPE_PUBLIC_KEY=pk_test_YOUR_KEY_HERE
STRIPE_SECRET_KEY=sk_test_YOUR_KEY_HERE
STRIPE_WEBHOOK_SECRET=whsec_YOUR_SECRET_HERE
```

## Step 3: Run Migrations (30 seconds)

```bash
python manage.py makemigrations payments
python manage.py migrate payments
```

## Step 4: Start Celery (1 minute)

### Terminal 1 - Celery Worker:
```bash
celery -A config worker -l info
```

### Terminal 2 - Celery Beat:
```bash
celery -A config beat -l info
```

## Step 5: Configure Webhook for Local Testing (1 minute)

### Option A: Using Stripe CLI (Recommended)

```bash
# Install Stripe CLI: https://stripe.com/docs/stripe-cli
stripe listen --forward-to localhost:8000/api/v1/payments/stripe/webhook/

# Copy the webhook secret (whsec_...) to your .env file
```

### Option B: Using ngrok

```bash
# Install ngrok: https://ngrok.com/
ngrok http 8000

# Use the HTTPS URL in Stripe Dashboard
# https://YOUR_NGROK_URL/api/v1/payments/stripe/webhook/
```

## Step 6: Start Django Server (30 seconds)

```bash
python manage.py runserver
```

## Step 7: Test the Integration (1 minute)

### Test 1: Access Admin

1. Go to: http://localhost:8000/admin/
2. Login with superuser credentials
3. Navigate to "Payments" section
4. Verify all models are visible

### Test 2: Create a Test Payment

Use this test card: **4242 4242 4242 4242**

```bash
# Get authentication token first
curl -X POST http://localhost:8000/api/v1/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "your@email.com", "password": "yourpassword"}'

# Create payment intent
curl -X POST http://localhost:8000/api/v1/payments/stripe/payments/create_payment_intent/ \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": "10.00",
    "currency": "usd",
    "description": "Test payment"
  }'
```

### Test 3: Trigger a Test Webhook

```bash
# Using Stripe CLI
stripe trigger payment_intent.succeeded
```

### Test 4: Check Webhook in Admin

1. Go to: http://localhost:8000/admin/payments/stripewebhookevent/
2. Verify webhook event is listed
3. Check that it's marked as "processed"

## Quick API Reference

### Create Payment Intent
```http
POST /api/v1/payments/stripe/payments/create_payment_intent/
Content-Type: application/json
Authorization: Bearer YOUR_TOKEN

{
  "amount": "99.99",
  "currency": "usd",
  "description": "Product purchase"
}
```

### List Payment Methods
```http
GET /api/v1/payments/stripe/payments/payment_methods/
Authorization: Bearer YOUR_TOKEN
```

### Create Subscription
```http
POST /api/v1/payments/stripe/subscriptions/create_subscription/
Content-Type: application/json
Authorization: Bearer YOUR_TOKEN

{
  "customer_id": "cus_...",
  "price_id": "price_...",
  "trial_period_days": 14
}
```

## Test Cards

| Card Number | Description |
|-------------|-------------|
| 4242 4242 4242 4242 | Success |
| 4000 0000 0000 0002 | Decline |
| 4000 0025 0000 3155 | 3D Secure Required |
| 4000 0000 0000 9995 | Insufficient Funds |

**Expiry:** Any future date
**CVV:** Any 3 digits
**ZIP:** Any 5 digits

## Common Issues & Solutions

### Issue: "No module named 'stripe'"
**Solution:**
```bash
pip install stripe==7.7.0
```

### Issue: "Webhook signature verification failed"
**Solution:**
- Check STRIPE_WEBHOOK_SECRET in .env
- Make sure you're using the correct secret
- For local testing, use Stripe CLI secret

### Issue: "Celery not processing webhooks"
**Solution:**
```bash
# Check if Celery is running
ps aux | grep celery

# Check if Redis is running
redis-cli ping

# Restart Celery worker
celery -A config worker -l info
```

### Issue: "Database migration errors"
**Solution:**
```bash
# Reset migrations
python manage.py migrate payments zero
python manage.py migrate payments
```

### Issue: "Cannot create customer"
**Solution:**
- Verify STRIPE_SECRET_KEY in .env
- Check API key is for test mode
- Verify internet connection

## Verify Installation

Run this checklist:

```bash
# 1. Check migrations
python manage.py showmigrations payments

# 2. Check Celery worker
ps aux | grep celery

# 3. Check Redis
redis-cli ping

# 4. Check admin access
curl http://localhost:8000/admin/

# 5. Check API documentation
curl http://localhost:8000/api/docs/
```

All should return successful responses.

## Next Steps

1. ✅ **Read Full Documentation**: `apps/payments/README.md`
2. ✅ **Create Products in Stripe**: https://dashboard.stripe.com/test/products
3. ✅ **Test Payment Flow**: Use test cards
4. ✅ **Test Subscriptions**: Create test subscription
5. ✅ **Review Webhook Events**: Check admin panel
6. ✅ **Configure Frontend**: Use STRIPE_PUBLIC_KEY

## Production Deployment

When ready for production:

1. Get live Stripe keys from: https://dashboard.stripe.com/apikeys
2. Update .env with live keys
3. Configure webhook endpoint in Stripe Dashboard
4. Review DEPLOYMENT.md for full checklist
5. Test thoroughly in staging environment

## Getting Help

- **Full Documentation**: `apps/payments/README.md`
- **Setup Guide**: `apps/payments/SETUP.md`
- **Deployment Guide**: `apps/payments/DEPLOYMENT.md`
- **Stripe Docs**: https://stripe.com/docs
- **Stripe Support**: https://support.stripe.com

## Summary

You should now have:

- ✅ Stripe library installed
- ✅ Environment variables configured
- ✅ Database migrated
- ✅ Celery workers running
- ✅ Webhook endpoint configured
- ✅ Test payment working
- ✅ Admin panel accessible

**Time to complete: ~5 minutes**

**Status: Ready to integrate with frontend! 🚀**
