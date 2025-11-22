# Payments App - Stripe Integration

Comprehensive Stripe payment integration for the ReAnalytics & Consulting platform. Handles payment processing, subscription management, commission payouts, and webhook events.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Installation](#installation)
- [Configuration](#configuration)
- [Models](#models)
- [API Endpoints](#api-endpoints)
- [Webhooks](#webhooks)
- [Usage Examples](#usage-examples)
- [Testing](#testing)
- [Security](#security)
- [Troubleshooting](#troubleshooting)

## Overview

The payments app provides a production-ready Stripe integration with:

- **Payment Processing**: One-time and recurring payments
- **Subscription Management**: Create, update, pause, resume, and cancel subscriptions
- **Customer Management**: Stripe customer records synced with platform users
- **Webhook Handling**: Idempotent processing of all Stripe events
- **Commission Payouts**: Automated payouts to agents via Stripe
- **Admin Interface**: Comprehensive Django admin with Stripe dashboard links

## Features

### Payment Processing
- Create payment intents with automatic or manual capture
- Confirm payments
- Process refunds (full or partial)
- Track payment status and errors
- Support for multiple payment methods (cards, bank transfers, etc.)

### Subscription Management
- Create subscriptions with trial periods
- Update subscription plans
- Cancel subscriptions (immediate or at period end)
- Pause and resume subscriptions
- Handle failed payments with dunning management

### Customer Management
- Automatic Stripe customer creation
- Sync customer data with platform users
- Manage payment methods
- Set default payment methods

### Webhook Processing
- Idempotent event processing
- Automatic retry on failure
- Async processing with Celery
- Complete audit trail

### Commission Payouts
- Automated payout creation
- Track payout status
- Handle payout failures
- Notifications to agents

## Installation

### Prerequisites

- Python 3.12+
- Django 4.2+
- PostgreSQL
- Redis (for Celery)
- Stripe account

### Install Dependencies

```bash
pip install stripe celery django-celery-beat
```

### Run Migrations

```bash
python manage.py makemigrations payments
python manage.py migrate payments
```

## Configuration

### Environment Variables

Add to your `.env` file:

```bash
# Stripe Configuration
STRIPE_PUBLIC_KEY=pk_test_...
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...

# Use test keys for development, live keys for production
```

### Settings

The app is already configured in `settings.py`:

```python
INSTALLED_APPS = [
    ...
    'apps.payments',
    ...
]

# Stripe settings (already configured)
STRIPE_PUBLIC_KEY = env('STRIPE_PUBLIC_KEY', default='')
STRIPE_SECRET_KEY = env('STRIPE_SECRET_KEY', default='')
STRIPE_WEBHOOK_SECRET = env('STRIPE_WEBHOOK_SECRET', default='')
```

### Stripe Dashboard Setup

1. **Create Webhook Endpoint** in Stripe Dashboard:
   - URL: `https://yourdomain.com/api/v1/payments/stripe/webhook/`
   - Events to listen to (see [Webhook Events](#webhook-events) section)

2. **Copy Webhook Secret** and add to `.env`:
   ```bash
   STRIPE_WEBHOOK_SECRET=whsec_...
   ```

3. **Configure Products and Prices** in Stripe Dashboard for subscriptions

## Models

### StripeCustomer

Maps platform users/customers to Stripe customers.

**Fields:**
- `user` (OneToOne): Platform user
- `customer` (OneToOne): Platform customer
- `stripe_customer_id`: Stripe customer ID (cus_...)
- `email`: Customer email
- `default_payment_method`: Default payment method ID

### StripePayment

Tracks individual payment transactions.

**Fields:**
- `transaction` (OneToOne): Related transaction
- `stripe_payment_intent_id`: Payment intent ID (pi_...)
- `stripe_charge_id`: Charge ID (ch_...)
- `customer`: Related Stripe customer
- `amount`, `currency`: Payment amount
- `status`: Payment status
- `payment_method_type`: Card, bank_transfer, etc.
- `card_brand`, `card_last4`: Card details (non-sensitive)
- `amount_refunded`: Refunded amount
- `stripe_fee`: Stripe processing fee

### StripeSubscription

Tracks recurring subscriptions.

**Fields:**
- `subscription` (OneToOne): Related subscription
- `stripe_subscription_id`: Subscription ID (sub_...)
- `stripe_customer_id`: Customer ID
- `stripe_price_id`: Price ID
- `status`: Subscription status
- `current_period_start`, `current_period_end`: Billing period
- `cancel_at_period_end`: Cancel flag
- `trial_start`, `trial_end`: Trial period

### StripeWebhookEvent

Audit trail for webhook events.

**Fields:**
- `stripe_event_id`: Event ID (evt_...)
- `event_type`: Event type (e.g., payment_intent.succeeded)
- `data`: Full event payload
- `processed`: Processing status
- `error_message`: Error details
- `retry_count`: Retry attempts

### StripePayout

Tracks commission payouts.

**Fields:**
- `commission_payment` (OneToOne): Related commission payment
- `stripe_payout_id`: Payout ID (po_...)
- `amount`, `currency`: Payout amount
- `status`: Payout status
- `arrival_date`: Expected arrival date
- `bank_last4`, `bank_name`: Bank details

## API Endpoints

### Payment Endpoints

#### Create Payment Intent
```http
POST /api/v1/payments/stripe/payments/create_payment_intent/
```

**Request:**
```json
{
  "amount": "99.99",
  "currency": "usd",
  "description": "Course purchase",
  "metadata": {
    "product_id": "uuid..."
  }
}
```

**Response:**
```json
{
  "payment_intent_id": "pi_...",
  "client_secret": "pi_...secret...",
  "status": "requires_payment_method",
  "payment": { ... }
}
```

#### Confirm Payment
```http
POST /api/v1/payments/stripe/payments/confirm_payment/
```

**Request:**
```json
{
  "payment_intent_id": "pi_..."
}
```

#### Request Refund
```http
POST /api/v1/payments/stripe/payments/refund/
```

**Request:**
```json
{
  "payment_intent_id": "pi_...",
  "amount": "50.00",
  "reason": "requested_by_customer"
}
```

#### List Payment Methods
```http
GET /api/v1/payments/stripe/payments/payment_methods/
```

#### Attach Payment Method
```http
POST /api/v1/payments/stripe/payments/attach_payment_method/
```

**Request:**
```json
{
  "payment_method_id": "pm_...",
  "customer_id": "cus_...",
  "set_as_default": true
}
```

### Subscription Endpoints

#### Create Subscription
```http
POST /api/v1/payments/stripe/subscriptions/create_subscription/
```

**Request:**
```json
{
  "customer_id": "cus_...",
  "price_id": "price_...",
  "trial_period_days": 14,
  "metadata": {
    "subscription_id": "uuid..."
  }
}
```

#### Update Subscription
```http
POST /api/v1/payments/stripe/subscriptions/update_subscription/
```

**Request:**
```json
{
  "subscription_id": "sub_...",
  "price_id": "price_..."
}
```

#### Cancel Subscription
```http
DELETE /api/v1/payments/stripe/subscriptions/{id}/cancel_subscription/
```

**Request:**
```json
{
  "at_period_end": true,
  "prorate": false
}
```

### Webhook Endpoint

```http
POST /api/v1/payments/stripe/webhook/
```

**Note:** This endpoint is for Stripe webhooks only. Configure it in your Stripe Dashboard.

## Webhooks

### Webhook Events

The integration handles these Stripe webhook events:

**Payment Events:**
- `payment_intent.succeeded` - Payment completed
- `payment_intent.payment_failed` - Payment failed
- `payment_intent.canceled` - Payment canceled
- `charge.refunded` - Refund processed
- `charge.dispute.created` - Dispute opened

**Subscription Events:**
- `customer.subscription.created` - New subscription
- `customer.subscription.updated` - Subscription changed
- `customer.subscription.deleted` - Subscription canceled
- `invoice.paid` - Invoice paid successfully
- `invoice.payment_failed` - Invoice payment failed
- `invoice.upcoming` - Invoice coming due (7 days)

**Customer Events:**
- `customer.created` - Customer created
- `customer.updated` - Customer updated
- `customer.deleted` - Customer deleted

**Payout Events:**
- `payout.paid` - Payout completed
- `payout.failed` - Payout failed
- `payout.canceled` - Payout canceled

### Webhook Security

Webhooks are verified using Stripe's signature verification:

```python
# Automatically handled in views.py
event = stripe.Webhook.construct_event(
    payload=request.body,
    sig_header=request.META['HTTP_STRIPE_SIGNATURE'],
    secret=settings.STRIPE_WEBHOOK_SECRET
)
```

### Idempotency

All webhook events are deduplicated using the event ID:

```python
# Events are stored and checked for duplicates
if StripeWebhookEvent.objects.filter(stripe_event_id=event_id).exists():
    return  # Skip duplicate event
```

## Usage Examples

### Process a Payment

```python
from apps.payments.services import StripeService
from decimal import Decimal

# Create payment intent
payment_intent = StripeService.create_payment_intent(
    amount=Decimal('99.99'),
    currency='usd',
    customer_id='cus_...',
    metadata={'transaction_id': 'txn_123'},
    idempotency_key='unique_key_123'
)

# Return client_secret to frontend
client_secret = payment_intent.client_secret
```

### Create a Subscription

```python
from apps.payments.services import StripeService

# Create subscription
subscription = StripeService.create_subscription(
    customer_id='cus_...',
    price_id='price_...',
    trial_period_days=14,
    metadata={'subscription_id': 'sub_123'}
)

# Get client secret for 3D Secure
if subscription.latest_invoice and subscription.latest_invoice.payment_intent:
    client_secret = subscription.latest_invoice.payment_intent.client_secret
```

### Process Commission Payout

```python
from apps.payments.tasks import process_stripe_payout

# Trigger payout (async)
process_stripe_payout.delay(str(commission_payment.id))
```

### Handle Webhook (Automatic)

Webhooks are automatically processed when Stripe sends them to your endpoint. The flow:

1. Webhook received at `/api/v1/payments/stripe/webhook/`
2. Signature verified
3. Event stored in database
4. Processing queued in Celery
5. Appropriate handler called
6. Event marked as processed

## Testing

### Test Mode

Use Stripe test keys for development:

```bash
STRIPE_PUBLIC_KEY=pk_test_...
STRIPE_SECRET_KEY=sk_test_...
```

### Test Cards

Stripe provides test cards:

- **Success:** 4242 4242 4242 4242
- **Decline:** 4000 0000 0000 0002
- **3D Secure:** 4000 0027 6000 3184

### Webhook Testing

Use Stripe CLI to forward webhooks to localhost:

```bash
stripe listen --forward-to localhost:8000/api/v1/payments/stripe/webhook/
```

### Unit Tests

Create tests in `apps/payments/tests/`:

```python
from django.test import TestCase
from apps.payments.services import StripeService

class StripeServiceTestCase(TestCase):
    def test_create_payment_intent(self):
        # Test payment intent creation
        pass
```

## Security

### Best Practices

1. **Webhook Verification**: Always verify webhook signatures
2. **Idempotency**: Use idempotency keys for critical operations
3. **Amount Validation**: Verify amounts match expected values
4. **Customer Validation**: Ensure customer belongs to user
5. **Rate Limiting**: Limit payment attempts per user
6. **PII Protection**: Never log card details
7. **HTTPS**: Always use HTTPS in production

### Environment Security

```bash
# Never commit these to version control
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
```

### Database Security

Sensitive fields are never stored:
- Card numbers
- CVV codes
- Full expiration dates

Only non-sensitive data is stored:
- Last 4 digits
- Brand (Visa, Mastercard, etc.)
- Expiration month/year

## Troubleshooting

### Webhook Not Processing

**Check:**
1. Webhook endpoint is accessible from internet
2. Webhook secret is correct in `.env`
3. Celery is running
4. Check `StripeWebhookEvent` table for errors

**Debug:**
```bash
# Check webhook events in admin
python manage.py shell
>>> from apps.payments.models import StripeWebhookEvent
>>> StripeWebhookEvent.objects.filter(processed=False)
```

### Payment Failing

**Check:**
1. Test card being used
2. Amount is >= $0.50 USD
3. Customer has valid payment method
4. Stripe API keys are correct

**Debug:**
```python
# Check payment in admin
# Look at error_code and error_message fields
```

### Commission Payout Failing

**Check:**
1. Bank account details are correct
2. Account has sufficient balance
3. Stripe account is verified
4. Check `StripePayout` model for failure details

### Subscription Not Renewing

**Check:**
1. Subscription status is 'active'
2. Payment method is valid
3. Check `invoice.payment_failed` webhooks
4. Review dunning level in subscription

## Celery Tasks

The following tasks run asynchronously:

- `process_stripe_webhook`: Process webhook events
- `calculate_transaction_commissions`: Calculate commissions
- `reverse_transaction_commissions`: Reverse on refund
- `process_stripe_payout`: Create payout
- `create_subscription_renewal_transaction`: Create renewal transaction
- `send_payment_failed_notification`: Notify on payment failure
- `send_dunning_email`: Dunning management emails
- `send_renewal_reminder`: Remind before renewal
- `sync_stripe_customer`: Sync customer data

## Admin Interface

Access the admin at `/admin/payments/`:

**Features:**
- View all payments, subscriptions, customers, payouts
- Filter by status, date, amount
- Search by Stripe IDs
- Direct links to Stripe Dashboard
- Retry failed webhooks
- View webhook event details

## API Documentation

Full API documentation available at:
- Swagger UI: `/api/docs/`
- ReDoc: `/api/redoc/`
- OpenAPI Schema: `/api/schema/`

## Support

For issues or questions:
1. Check this README
2. Review Stripe documentation
3. Check webhook event logs
4. Review Celery task logs
5. Contact development team

## License

Internal use only - ReAnalytics & Consulting Platform
