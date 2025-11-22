# PayPal Integration Setup Guide

## Table of Contents
1. [PayPal Account Setup](#paypal-account-setup)
2. [REST API App Configuration](#rest-api-app-configuration)
3. [Webhook Configuration](#webhook-configuration)
4. [Environment Variables](#environment-variables)
5. [Testing Configuration](#testing-configuration)
6. [Production Configuration](#production-configuration)

## PayPal Account Setup

### 1. Create PayPal Business Account

1. Go to [PayPal Business](https://www.paypal.com/bizsignup)
2. Select "Business Account"
3. Complete registration with business details
4. Verify email address
5. Complete business verification (may require documentation)

### 2. Access Developer Dashboard

1. Go to [PayPal Developer Dashboard](https://developer.paypal.com/dashboard/)
2. Log in with your PayPal Business account
3. You'll see Sandbox and Live environments

## REST API App Configuration

### Sandbox Configuration (Development)

1. **Navigate to Sandbox:**
   - Click "Sandbox" in the top menu
   - Click "Accounts" to view test accounts

2. **Create REST API App:**
   - Go to "Apps & Credentials" tab
   - Click "Create App"
   - App Name: `ReAnalytics Development`
   - Select "Merchant" account type
   - Click "Create App"

3. **Get API Credentials:**
   ```
   Client ID: [SANDBOX_CLIENT_ID]
   Secret: [SANDBOX_SECRET]
   ```
   - Copy these credentials
   - Store securely (never commit to version control)

4. **Configure App Settings:**
   - Return URL: `http://localhost:8000/payments/paypal/return/`
   - Cancel URL: `http://localhost:8000/payments/paypal/cancel/`
   - App Feature Options:
     - ✓ Accept payments
     - ✓ Process payments
     - ✓ Payouts
     - ✓ Subscriptions

### Production Configuration

1. **Switch to Live:**
   - Click "Live" in the top menu
   - Go to "Apps & Credentials"

2. **Create Production App:**
   - Click "Create App"
   - App Name: `ReAnalytics Production`
   - Select "Merchant" account type
   - Click "Create App"

3. **Get Live Credentials:**
   ```
   Client ID: [LIVE_CLIENT_ID]
   Secret: [LIVE_SECRET]
   ```

4. **Configure Production URLs:**
   - Return URL: `https://api.reanalytics.com/payments/paypal/return/`
   - Cancel URL: `https://api.reanalytics.com/payments/paypal/cancel/`

## Webhook Configuration

### 1. Create Webhook Endpoint

#### Sandbox Webhooks:

1. In Developer Dashboard, go to "Apps & Credentials"
2. Select your Sandbox app
3. Scroll to "Webhooks" section
4. Click "Add Webhook"

5. **Webhook URL:**
   ```
   https://your-ngrok-url.ngrok.io/api/v1/payments/paypal/webhook/
   ```
   Or for local testing with ngrok:
   ```bash
   ngrok http 8000
   # Use the HTTPS URL provided
   ```

6. **Event Types to Subscribe:**

   **Payment Events:**
   - PAYMENT.CAPTURE.COMPLETED
   - PAYMENT.CAPTURE.DENIED
   - PAYMENT.CAPTURE.REFUNDED
   - PAYMENT.CAPTURE.REVERSED
   - PAYMENT.CAPTURE.PENDING

   **Order Events:**
   - CHECKOUT.ORDER.APPROVED
   - CHECKOUT.ORDER.COMPLETED

   **Subscription Events:**
   - BILLING.SUBSCRIPTION.CREATED
   - BILLING.SUBSCRIPTION.ACTIVATED
   - BILLING.SUBSCRIPTION.UPDATED
   - BILLING.SUBSCRIPTION.CANCELLED
   - BILLING.SUBSCRIPTION.SUSPENDED
   - BILLING.SUBSCRIPTION.EXPIRED
   - BILLING.SUBSCRIPTION.PAYMENT.FAILED

   **Payout Events:**
   - PAYMENT.PAYOUTS-ITEM.SUCCEEDED
   - PAYMENT.PAYOUTS-ITEM.FAILED
   - PAYMENT.PAYOUTS-ITEM.DENIED
   - PAYMENT.PAYOUTS-ITEM.BLOCKED
   - PAYMENT.PAYOUTS-ITEM.REFUNDED
   - PAYMENT.PAYOUTS-ITEM.RETURNED
   - PAYMENT.PAYOUTS-ITEM.CANCELLED

7. Click "Subscribe" for each event type

8. **Get Webhook ID:**
   - After creating webhook, copy the Webhook ID
   - Format: `WH-XXXXXXXXX`
   - Store this for environment variables

#### Production Webhooks:

1. Switch to "Live" mode
2. Go to your Production app
3. Add webhook with production URL:
   ```
   https://api.reanalytics.com/api/v1/payments/paypal/webhook/
   ```
4. Subscribe to same event types
5. Save Production Webhook ID

### 2. Verify Webhook Signature

The webhook endpoint automatically verifies signatures using:
- Transmission ID
- Transmission Time
- Certificate URL
- Actual Signature
- Auth Algorithm
- Webhook ID

## Environment Variables

### Development (.env.development)

```bash
# PayPal Sandbox Configuration
PAYPAL_MODE=sandbox
PAYPAL_CLIENT_ID=YOUR_SANDBOX_CLIENT_ID
PAYPAL_CLIENT_SECRET=YOUR_SANDBOX_CLIENT_SECRET
PAYPAL_WEBHOOK_ID=WH-SANDBOX_WEBHOOK_ID

# Webhook URLs (for local testing with ngrok)
PAYPAL_RETURN_URL=http://localhost:3000/payment/success
PAYPAL_CANCEL_URL=http://localhost:3000/payment/cancel
```

### Production (.env.production)

```bash
# PayPal Live Configuration
PAYPAL_MODE=live
PAYPAL_CLIENT_ID=YOUR_LIVE_CLIENT_ID
PAYPAL_CLIENT_SECRET=YOUR_LIVE_CLIENT_SECRET
PAYPAL_WEBHOOK_ID=WH-LIVE_WEBHOOK_ID

# Production URLs
PAYPAL_RETURN_URL=https://app.reanalytics.com/payment/success
PAYPAL_CANCEL_URL=https://app.reanalytics.com/payment/cancel
```

### Settings.py Configuration

```python
# PayPal Configuration
PAYPAL_MODE = env('PAYPAL_MODE', default='sandbox')
PAYPAL_CLIENT_ID = env('PAYPAL_CLIENT_ID', default='')
PAYPAL_CLIENT_SECRET = env('PAYPAL_CLIENT_SECRET', default='')
PAYPAL_WEBHOOK_ID = env('PAYPAL_WEBHOOK_ID', default='')

# Validate PayPal configuration
if not PAYPAL_CLIENT_ID or not PAYPAL_CLIENT_SECRET:
    logger.warning("PayPal credentials not configured")
```

## Testing Configuration

### 1. Sandbox Test Accounts

PayPal provides test accounts for development:

1. Go to "Sandbox > Accounts"
2. You'll see pre-created test accounts:
   - **Personal (Buyer):** For testing purchases
   - **Business (Merchant):** For receiving payments

3. **Get Test Account Credentials:**
   - Click on account email
   - View/Edit to see password
   - Use these for testing purchases

### 2. Test Credit Cards

PayPal Sandbox accepts test card numbers:

```
Visa:
4111111111111111
4032037616466571

Mastercard:
5425233430109903
2222420000001113

Amex:
378282246310005

CVV: Any 3 digits
Expiry: Any future date
```

### 3. Webhook Testing

Use PayPal Webhook Simulator:

1. Go to Developer Dashboard
2. Navigate to "Webhooks" in sandbox
3. Click "Simulate" for your webhook
4. Select event type to test
5. Modify payload if needed
6. Click "Send Request"
7. Check your application logs

### 4. Local Development with ngrok

```bash
# Install ngrok
brew install ngrok  # macOS
# or
snap install ngrok  # Linux

# Start ngrok tunnel
ngrok http 8000

# Update webhook URL in PayPal Dashboard with ngrok URL
# Example: https://abc123.ngrok.io/api/v1/payments/paypal/webhook/
```

## Production Configuration

### 1. Pre-Production Checklist

- [ ] Business account fully verified
- [ ] Bank account linked and verified
- [ ] Business information complete
- [ ] Tax information submitted (if required)
- [ ] Payout preferences configured
- [ ] Live API credentials obtained
- [ ] Production webhook URL configured
- [ ] SSL certificate installed and valid

### 2. Payout Configuration

1. **Configure Payout Method:**
   - Go to "Settings > Payment Preferences"
   - Set up bank account for receiving funds
   - Configure payout schedule

2. **Payout Approval Settings:**
   - Navigate to "Payouts"
   - Set approval requirements
   - Configure notification preferences

3. **Payout Limits:**
   - Check daily/monthly payout limits
   - Request limit increases if needed
   - Verify with PayPal support

### 3. Security Settings

1. **Enable Two-Factor Authentication:**
   - Go to "Security Center"
   - Enable 2FA for account access
   - Add backup authentication methods

2. **API Security:**
   - Rotate API credentials regularly
   - Use environment variables (never hardcode)
   - Implement IP whitelist if possible

3. **Webhook Security:**
   - Always verify webhook signatures
   - Use HTTPS for webhook endpoints
   - Log all webhook attempts
   - Monitor for suspicious activity

### 4. Monitoring and Alerts

1. **Set Up Notifications:**
   - Configure email notifications for:
     - Large transactions
     - Failed payments
     - Payout issues
     - Webhook failures

2. **Dashboard Monitoring:**
   - Check PayPal Dashboard daily
   - Monitor transaction volume
   - Review chargebacks/disputes
   - Check account balance

3. **Application Monitoring:**
   - Set up Sentry/logging for errors
   - Monitor webhook processing rates
   - Track API response times
   - Alert on failed transactions

## Troubleshooting

### Common Setup Issues

1. **"Invalid client credentials"**
   - Verify CLIENT_ID and SECRET are correct
   - Ensure PAYPAL_MODE matches credentials (sandbox/live)
   - Check for extra spaces in credentials

2. **"Webhook signature verification failed"**
   - Verify PAYPAL_WEBHOOK_ID is correct
   - Ensure webhook URL uses HTTPS in production
   - Check that request body is not modified

3. **"Insufficient permissions"**
   - Verify all required scopes are enabled in app settings
   - Check business account verification status
   - Contact PayPal support if needed

4. **"Payout failed"**
   - Verify recipient has PayPal account
   - Check payout limits not exceeded
   - Verify sufficient balance
   - Confirm bank account verified

### Getting Help

1. **PayPal Developer Documentation:**
   - [REST API Reference](https://developer.paypal.com/api/rest/)
   - [Webhooks Guide](https://developer.paypal.com/api/rest/webhooks/)

2. **PayPal Developer Community:**
   - [Developer Forum](https://developer.paypal.com/community/)
   - [Stack Overflow](https://stackoverflow.com/questions/tagged/paypal)

3. **PayPal Support:**
   - Business Support: 1-888-221-1161
   - Developer Support: Through developer dashboard
   - Integration Support: integration@paypal.com

## Next Steps

After completing setup:

1. ✅ Test payment flow in sandbox
2. ✅ Test subscription creation and billing
3. ✅ Test payout functionality
4. ✅ Verify webhook processing
5. ✅ Review security settings
6. ✅ Test error scenarios
7. ✅ Perform load testing
8. ✅ Get production credentials
9. ✅ Configure production webhooks
10. ✅ Deploy to production

## Security Best Practices

1. **Never expose credentials:**
   - Use environment variables
   - Add .env to .gitignore
   - Use secrets management (AWS Secrets Manager, etc.)

2. **Webhook security:**
   - Always verify signatures
   - Use HTTPS only
   - Implement rate limiting
   - Log all webhook attempts

3. **API security:**
   - Use latest API version
   - Implement retry logic with exponential backoff
   - Handle errors gracefully
   - Log all API calls

4. **Data security:**
   - Never store PayPal credentials
   - Don't log sensitive data
   - Encrypt data at rest
   - Use secure connections (TLS 1.2+)

5. **Access control:**
   - Limit API access to specific IPs if possible
   - Use role-based access control
   - Regularly review access logs
   - Rotate credentials periodically

## Compliance

Ensure compliance with:
- PCI DSS (if storing any payment data)
- GDPR (if serving EU customers)
- CCPA (if serving California customers)
- PayPal Acceptable Use Policy
- Industry-specific regulations

## Support Contact

For integration support:
- Email: development@reanalytics.com
- Slack: #paypal-integration
- Documentation: /docs/payments/paypal/
