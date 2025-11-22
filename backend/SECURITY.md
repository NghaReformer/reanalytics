# Security Policy - ReAnalytics Backend

## Table of Contents
1. [Secrets Management](#secrets-management)
2. [Secret Rotation Procedures](#secret-rotation-procedures)
3. [Production Deployment Checklist](#production-deployment-checklist)
4. [Security Best Practices](#security-best-practices)
5. [Incident Response](#incident-response)

## Secrets Management

### Environment Variables

**CRITICAL**: The `.env` file contains sensitive credentials and MUST NEVER be committed to version control.

**Current Security Status**:
- ✅ `.env` added to `.gitignore`
- ✅ `.env.example` template created for safe version control
- ⚠️ If `.env` was previously committed, see [Emergency Secret Rotation](#emergency-secret-rotation)

### Required Secrets

| Secret | Purpose | Rotation Frequency |
|--------|---------|-------------------|
| `SECRET_KEY` | Django cryptographic signing | Every 90 days or on compromise |
| `DATABASE_URL` | PostgreSQL connection | Every 90 days |
| `STRIPE_SECRET_KEY` | Stripe API access | Immediately on compromise |
| `STRIPE_WEBHOOK_SECRET` | Stripe webhook verification | Immediately on compromise |
| `PAYPAL_CLIENT_SECRET` | PayPal API access | Immediately on compromise |
| `QUICKBOOKS_CLIENT_SECRET` | QuickBooks API access | Immediately on compromise |
| `BREVO_API_KEY` | Email service access | Every 90 days |
| `SENTRY_DSN` | Error tracking | Low priority |

## Secret Rotation Procedures

### 1. Django SECRET_KEY Rotation

**When to rotate**:
- Every 90 days (scheduled)
- Immediately if exposed in logs, version control, or unauthorized access

**Steps**:
```bash
# 1. Generate new secret key
python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'

# 2. Update .env file with new key
# SECRET_KEY=<new-key-here>

# 3. Restart Django application
./start_server.sh

# 4. Invalidate all user sessions (optional but recommended)
python manage.py clearsessions

# 5. Notify users to re-login
```

**Impact**: All existing sessions will be invalidated. Users will need to re-authenticate.

### 2. Database Credentials Rotation

**When to rotate**:
- Every 90 days (scheduled)
- Immediately if credentials are compromised

**Steps**:
```bash
# 1. Connect to PostgreSQL as superuser
sudo -u postgres psql

# 2. Change password for database user
ALTER USER reanalytics WITH PASSWORD 'new_strong_password_here';
\q

# 3. Update .env file
# DATABASE_URL=postgresql://reanalytics:new_strong_password_here@localhost:5432/reanalytics

# 4. Test connection
python manage.py dbshell

# 5. Restart application
./start_server.sh
```

**Impact**: Brief downtime during restart (< 5 seconds).

### 3. Stripe API Key Rotation

**When to rotate**:
- Immediately on suspected compromise
- Every 180 days (recommended)

**Steps**:
```bash
# 1. Login to Stripe Dashboard: https://dashboard.stripe.com/apikeys

# 2. Click "Create secret key" with appropriate name/permissions

# 3. Copy new secret key (sk_live_...)

# 4. Update .env file
# STRIPE_SECRET_KEY=sk_live_NEW_KEY_HERE

# 5. Update webhook secret if rotating webhooks
# - Go to Webhooks in Stripe Dashboard
# - Create new endpoint or update existing
# - Copy webhook signing secret (whsec_...)
# STRIPE_WEBHOOK_SECRET=whsec_NEW_SECRET_HERE

# 6. Restart application
./start_server.sh

# 7. Test webhook endpoint
# POST test event from Stripe Dashboard

# 8. Delete old API key from Stripe Dashboard
```

**Impact**: No downtime if done during low-traffic period. Old key can remain active briefly for transition.

### 4. PayPal API Credentials Rotation

**When to rotate**:
- Immediately on suspected compromise
- Every 180 days (recommended)

**Steps**:
```bash
# 1. Login to PayPal Developer Dashboard: https://developer.paypal.com/dashboard/

# 2. Navigate to Apps & Credentials

# 3. Create new app or regenerate credentials for existing app

# 4. Copy new Client ID and Secret

# 5. Update .env file
# PAYPAL_CLIENT_ID=NEW_CLIENT_ID_HERE
# PAYPAL_CLIENT_SECRET=NEW_CLIENT_SECRET_HERE

# 6. Update webhook configuration if needed
# PAYPAL_WEBHOOK_ID=NEW_WEBHOOK_ID_HERE

# 7. Restart application
./start_server.sh

# 8. Test PayPal integration
# - Create test payment
# - Verify webhook delivery
```

**Impact**: Minimal if done correctly. Test thoroughly before removing old credentials.

### 5. QuickBooks OAuth Credentials Rotation

**When to rotate**:
- Every 180 days
- Immediately on compromise

**Steps**:
```bash
# 1. Login to Intuit Developer Dashboard: https://developer.intuit.com/app/developer/dashboard

# 2. Navigate to your app's Keys & Credentials

# 3. Generate new Client ID and Secret

# 4. Update .env file
# QUICKBOOKS_CLIENT_ID=NEW_CLIENT_ID_HERE
# QUICKBOOKS_CLIENT_SECRET=NEW_CLIENT_SECRET_HERE

# 5. Update redirect URI if needed
# QUICKBOOKS_REDIRECT_URI=https://yourdomain.com/api/v1/quickbooks/callback

# 6. Restart application
./start_server.sh

# 7. Re-authenticate all connected QuickBooks accounts
# - Notify users to reconnect
# - Existing connections will be invalidated
```

**Impact**: All users will need to re-authorize QuickBooks connection.

## Emergency Secret Rotation

**If `.env` file was committed to version control**:

```bash
# 1. IMMEDIATELY add .env to .gitignore
echo ".env" >> .gitignore

# 2. Remove .env from git history (DESTRUCTIVE - creates new commit history)
git filter-branch --force --index-filter \
  "git rm --cached --ignore-unmatch .env" \
  --prune-empty --tag-name-filter cat -- --all

# 3. Force push to remote (COORDINATE WITH TEAM FIRST)
git push origin --force --all
git push origin --force --tags

# 4. Rotate ALL secrets immediately:
# - Django SECRET_KEY
# - Database password
# - Stripe keys
# - PayPal credentials
# - QuickBooks credentials
# - Brevo API key
# - Any other API keys

# 5. Notify all team members to delete local repository and re-clone
# DO NOT just pull - the old history must be completely removed

# 6. Monitor for unauthorized access:
# - Check Stripe/PayPal dashboards for unusual activity
# - Review database access logs
# - Check application logs for failed auth attempts

# 7. Consider git history permanently compromised
# - Use a secrets scanner to verify no other secrets exist
# - Implement pre-commit hooks to prevent future exposure
```

**Alternative (Safer but more complex)**: Use tools like [BFG Repo-Cleaner](https://rtyley.github.io/bfg-repo-cleaner/) or [git-filter-repo](https://github.com/newren/git-filter-repo).

## Production Deployment Checklist

### Before First Deployment

- [ ] Copy `.env.example` to `.env`
- [ ] Generate strong SECRET_KEY (50+ characters, random)
- [ ] Set `DEBUG=False`
- [ ] Configure `ALLOWED_HOSTS` with actual domain
- [ ] Set up production database with strong password
- [ ] Configure Redis with authentication (requirepass)
- [ ] Obtain production Stripe API keys
- [ ] Obtain production PayPal credentials
- [ ] Set up Sentry for error tracking
- [ ] Configure email backend (Brevo or SMTP)
- [ ] Set `SECURE_SSL_REDIRECT=True`
- [ ] Configure CORS for frontend domain only
- [ ] Set file permissions on .env: `chmod 600 .env`
- [ ] Verify .env is in .gitignore
- [ ] Set up webhook endpoints in Stripe/PayPal dashboards
- [ ] Configure firewall rules (database, Redis)
- [ ] Set up SSL certificates (Let's Encrypt or commercial)
- [ ] Configure reverse proxy (Nginx/Apache)
- [ ] Set up automated backups (database, media files)
- [ ] Configure monitoring (Prometheus, Grafana)
- [ ] Test webhook delivery
- [ ] Run security scan (`python manage.py check --deploy`)

### Post-Deployment

- [ ] Test all API endpoints
- [ ] Verify authentication works
- [ ] Test payment flows (Stripe, PayPal)
- [ ] Verify webhook processing
- [ ] Check error tracking (Sentry)
- [ ] Monitor performance metrics
- [ ] Verify email sending
- [ ] Test commission calculations
- [ ] Review audit logs

## Security Best Practices

### 1. Secrets Management

**DO**:
- ✅ Use environment variables for all secrets
- ✅ Use different credentials for dev/staging/prod
- ✅ Rotate secrets regularly (calendar reminders)
- ✅ Use a password manager for team credentials
- ✅ Use secrets manager in production (AWS Secrets Manager, HashiCorp Vault)
- ✅ Restrict .env file permissions: `chmod 600 .env`
- ✅ Use strong, random passwords (20+ characters)

**DON'T**:
- ❌ Commit .env to version control
- ❌ Share secrets via email/Slack
- ❌ Use weak or default passwords
- ❌ Reuse secrets across environments
- ❌ Store secrets in code comments
- ❌ Log sensitive data (API keys, passwords)
- ❌ Share production credentials with developers

### 2. Database Security

- Use connection pooling with PgBouncer
- Enable SSL for database connections in production
- Regular backups (automated, tested)
- Principle of least privilege (separate users for read/write)
- Monitor slow queries and optimize
- Enable query logging in production (sanitized)

### 3. API Security

- Rate limiting configured (see settings.py)
- JWT token expiration: 5 hours (refresh: 1 day)
- CORS restricted to specific domains
- CSRF protection enabled
- Input validation on all endpoints
- SQL injection prevention (Django ORM)
- XSS prevention (DRF serializers)

### 4. Payment Security

- Never log full credit card numbers
- Use Stripe/PayPal tokenization
- Verify webhook signatures
- IP whitelist webhook endpoints (Stripe, PayPal)
- TLS 1.2+ required for payment endpoints
- PCI DSS compliance (if storing card data - currently we don't)

### 5. Monitoring & Logging

- Audit logs enabled for all sensitive operations
- Failed login attempts logged
- Monitor for unusual patterns (data access, API calls)
- Set up alerts for:
  - Failed authentication spikes
  - Database errors
  - Payment failures
  - Webhook failures
  - Unusual commission calculations

## Incident Response

### Suspected Secret Exposure

1. **Assess scope** - What was exposed? When? For how long?
2. **Rotate immediately** - Follow rotation procedures above
3. **Review logs** - Check for unauthorized access
4. **Notify stakeholders** - Internal team, affected users
5. **Document** - Create incident report
6. **Post-mortem** - Identify how it happened, prevent recurrence

### Data Breach

1. **Contain** - Revoke access, disable compromised accounts
2. **Assess** - What data was accessed? How many users affected?
3. **Notify** - Legal team, compliance officer, affected users
4. **Remediate** - Patch vulnerabilities, rotate all secrets
5. **Monitor** - Enhanced logging for suspicious activity
6. **Comply** - Follow GDPR, CCPA, or applicable regulations

### Suspicious Activity

1. **Monitor** - Review audit logs, access patterns
2. **Alert** - Notify security team
3. **Investigate** - Determine if legitimate or malicious
4. **Block** - IP blocking, account suspension if needed
5. **Document** - Record findings and actions taken

## Contact

For security concerns, contact:
- Security Team: security@reanalytics.com
- Emergency Hotline: [TO BE CONFIGURED]

## References

- [Django Security](https://docs.djangoproject.com/en/5.1/topics/security/)
- [Stripe Security Best Practices](https://stripe.com/docs/security/guide)
- [PayPal Security Guidelines](https://developer.paypal.com/api/rest/security/)
- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [NIST Cybersecurity Framework](https://www.nist.gov/cyberframework)

---

**Last Updated**: 2025-11-22  
**Next Review**: 2026-02-22 (90 days)
