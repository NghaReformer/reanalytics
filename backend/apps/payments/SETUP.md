# Stripe Payment Integration Setup Guide

Quick setup guide for the Stripe payment integration.

## Prerequisites

- Stripe account (test account for development)
- PostgreSQL database
- Redis server (for Celery)
- Python 3.12+

## Installation Steps

### 1. Install Stripe Python Library

```bash
cd /mnt/d/scripts_path/reanalytics/backend
source .venv/bin/activate  # or your virtual environment
pip install stripe==7.7.0
```

### 2. Add Environment Variables

Create or update `.env` file in the project root:

```bash
# Stripe Test Keys (get from https://dashboard.stripe.com/test/apikeys)
STRIPE_PUBLIC_KEY=pk_test_51...
STRIPE_SECRET_KEY=sk_test_51...
STRIPE_WEBHOOK_SECRET=whsec_...

# For production, use live keys:
# STRIPE_PUBLIC_KEY=pk_live_51...
# STRIPE_SECRET_KEY=sk_live_51...
# STRIPE_WEBHOOK_SECRET=whsec_...
```

### 3. Run Database Migrations

```bash
python manage.py makemigrations payments
python manage.py migrate payments
```

### 4. Create Django Superuser (if not exists)

```bash
python manage.py createsuperuser
```

### 5. Start Celery Worker

In a separate terminal:

```bash
cd /mnt/d/scripts_path/reanalytics/backend
source .venv/bin/activate
celery -A config worker -l info
```

### 6. Start Celery Beat (for scheduled tasks)

In another terminal:

```bash
cd /mnt/d/scripts_path/reanalytics/backend
source .venv/bin/activate
celery -A config beat -l info
```

### 7. Start Development Server

```bash
python manage.py runserver
```

## Stripe Dashboard Configuration

### 1. Create Products and Prices

1. Go to https://dashboard.stripe.com/test/products
2. Click "Add product"
3. Enter product details
4. Add pricing (one-time or recurring)
5. Save product
6. Note the `price_id` (starts with `price_`)

### 2. Configure Webhook Endpoint

#### For Local Development (using Stripe CLI):

1. Install Stripe CLI: https://stripe.com/docs/stripe-cli
2. Login: `stripe login`
3. Forward webhooks to local server:
   ```bash
   stripe listen --forward-to localhost:8000/api/v1/payments/stripe/webhook/
   ```
4. Copy the webhook secret (starts with `whsec_`) to `.env`

#### For Production:

1. Go to https://dashboard.stripe.com/webhooks
2. Click "Add endpoint"
3. Endpoint URL: `https://yourdomain.com/api/v1/payments/stripe/webhook/`
4. Select events to listen for:
   - `payment_intent.succeeded`
   - `payment_intent.payment_failed`
   - `payment_intent.canceled`
   - `charge.refunded`
   - `charge.dispute.created`
   - `customer.subscription.created`
   - `customer.subscription.updated`
   - `customer.subscription.deleted`
   - `invoice.paid`
   - `invoice.payment_failed`
   - `invoice.upcoming`
   - `customer.created`
   - `customer.updated`
   - `customer.deleted`
   - `payout.paid`
   - `payout.failed`
   - `payout.canceled`
5. Copy webhook secret to `.env`

## Testing the Integration

### 1. Access Admin Panel

Navigate to: http://localhost:8000/admin/

Login with superuser credentials.

### 2. Test Payment Creation

Use test card: 4242 4242 4242 4242

```bash
curl -X POST http://localhost:8000/api/v1/payments/stripe/payments/create_payment_intent/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": "99.99",
    "currency": "usd",
    "description": "Test payment"
  }'
```

### 3. Test Webhook

Trigger a test webhook from Stripe Dashboard or CLI:

```bash
stripe trigger payment_intent.succeeded
```

Check admin panel at `/admin/payments/stripewebhookevent/` to verify receipt.

### 4. View API Documentation

- Swagger UI: http://localhost:8000/api/docs/
- ReDoc: http://localhost:8000/api/redoc/

## Verification Checklist

- [ ] Stripe API keys configured in `.env`
- [ ] Migrations applied successfully
- [ ] Celery worker running
- [ ] Webhook endpoint configured in Stripe
- [ ] Test payment completes successfully
- [ ] Webhook events received and processed
- [ ] Admin panel accessible

## Troubleshooting

### Import Error: No module named 'stripe'

```bash
pip install stripe==7.7.0
```

### Webhook Signature Verification Failed

- Check `STRIPE_WEBHOOK_SECRET` in `.env`
- Ensure webhook secret matches Stripe dashboard
- For local dev, use Stripe CLI secret

### Celery Not Processing Tasks

```bash
# Check Celery is running
ps aux | grep celery

# Check Redis is running
redis-cli ping
```

### Database Errors

```bash
# Reset migrations if needed
python manage.py migrate payments zero
python manage.py migrate payments
```

## Next Steps

1. **Create Products**: Set up products and prices in Stripe Dashboard
2. **Test Payments**: Use test cards to verify payment flow
3. **Configure Webhooks**: Set up webhook endpoint
4. **Test Subscriptions**: Create test subscriptions
5. **Setup Monitoring**: Configure Sentry or logging
6. **Production Deploy**: Switch to live Stripe keys

## Additional Resources

- [Stripe Documentation](https://stripe.com/docs)
- [Stripe API Reference](https://stripe.com/docs/api)
- [Stripe Testing](https://stripe.com/docs/testing)
- [Stripe Webhooks](https://stripe.com/docs/webhooks)
- [Stripe CLI](https://stripe.com/docs/stripe-cli)

## Support

For questions or issues, check:
1. README.md in this directory
2. Stripe Dashboard logs
3. Django logs
4. Celery logs
