# Email Templates Quick Reference

## Overview

Comprehensive email notification templates for ReAnalytics & Consulting platform. All templates include both HTML and plain text versions.

**Location:** `/mnt/d/scripts_path/reanalytics/backend/templates/emails/`

## Template List

| Template Name | Purpose | Key Context Variables |
|--------------|---------|---------------------|
| `welcome` | Welcome new users | `user`, `verification_url` |
| `email_verification` | Verify email address | `user`, `verification_url`, `expiration_hours` |
| `password_reset` | Reset password link | `user`, `reset_url`, `expiration_minutes` |
| `transaction_confirmation` | Confirm purchases | `transaction`, `customer`, `items` |
| `commission_notification` | Notify commission earned | `commission`, `agent`, `transaction` |
| `payment_receipt` | Commission payment receipt | `payment`, `agent`, `commissions` |
| `subscription_renewed` | Subscription renewed | `subscription`, `plan`, `amount` |
| `subscription_reminder` | Renewal reminder | `subscription`, `days_until_renewal` |
| `subscription_cancelled` | Cancellation confirmation | `subscription`, `end_date` |
| `dunning_reminder_1` | Payment failed (Day 2) | `subscription`, `amount_due`, `days_overdue` |
| `dunning_reminder_2` | Payment failed (Day 4) | `subscription`, `amount_due`, `days_overdue` |
| `dunning_reminder_3` | Payment failed (Day 8) | `subscription`, `amount_due`, `days_overdue` |
| `dunning_reminder_4` | Payment failed (Day 16) | `subscription`, `amount_due`, `days_overdue` |
| `dunning_reminder_5` | Account suspended (Day 32) | `subscription`, `amount_due`, `days_overdue` |
| `agent_approved` | Agent application approved | `agent`, `commission_rates` |
| `agent_rejected` | Agent application rejected | `customer`, `reason`, `reapply_date` |
| `system_alert` | Admin system alerts | `alert_title`, `alert_level`, `message`, `details` |

## Quick Usage Examples

### 1. Send Welcome Email

```python
from apps.notifications.tasks import send_email_notification

send_email_notification.delay(
    recipient_email=user.email,
    subject='Welcome to ReAnalytics & Consulting',
    template_name='welcome',
    context={
        'user': user,
        'verification_url': f'https://reanalytics.com/verify/{token}',
    }
)
```

### 2. Send Transaction Confirmation

```python
send_email_notification.delay(
    recipient_email=customer.email,
    subject='Transaction Confirmation',
    template_name='transaction_confirmation',
    context={
        'transaction': transaction,
        'customer': customer,
        'items': transaction.items.all(),
    }
)
```

### 3. Send Commission Notification

```python
send_email_notification.delay(
    recipient_email=agent.user.email,
    subject='You Earned a Commission!',
    template_name='commission_notification',
    context={
        'commission': commission,
        'agent': agent,
        'transaction': transaction,
        'dashboard_url': settings.FRONTEND_URL,
    }
)
```

### 4. Send Dunning Reminder

```python
# Determine level based on days overdue
dunning_levels = {
    2: 'dunning_reminder_1',
    4: 'dunning_reminder_2',
    8: 'dunning_reminder_3',
    16: 'dunning_reminder_4',
    32: 'dunning_reminder_5',
}

template_name = dunning_levels.get(subscription.days_overdue)

send_email_notification.delay(
    recipient_email=subscription.customer.email,
    subject='Payment Required - Action Needed',
    template_name=template_name,
    context={
        'subscription': subscription,
        'amount_due': subscription.amount_due,
        'days_overdue': subscription.days_overdue,
        'update_payment_url': f'{settings.FRONTEND_URL}/subscription/payment',
    }
)
```

### 5. Send System Alert

```python
send_email_notification.delay(
    recipient_email='admin@reanalytics.com',
    subject='Critical: Database Connection Error',
    template_name='system_alert',
    context={
        'alert_title': 'Database Connection Error',
        'alert_level': 'critical',
        'message': 'Primary database connection failed',
        'details': {
            'source': 'Database Monitor',
            'environment': 'Production',
            'error_message': str(error),
            'action_required': 'Immediate investigation required',
        },
    }
)
```

## Template Integration with Celery Tasks

### Update Existing Tasks

The email tasks in `apps/notifications/tasks.py` can use these templates:

```python
from celery import shared_task
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings

@shared_task(bind=True, max_retries=3)
def send_email_notification(self, recipient_email, subject, template_name, context):
    """
    Send email using template with both HTML and text versions.

    Args:
        recipient_email: Recipient email address
        subject: Email subject line
        template_name: Template name (without .html/.txt extension)
        context: Dictionary of context variables for template
    """
    try:
        # Add default context variables
        context.setdefault('frontend_url', settings.FRONTEND_URL)

        # Render both versions
        html_content = render_to_string(f'emails/{template_name}.html', context)
        text_content = render_to_string(f'emails/{template_name}.txt', context)

        # Create multipart email
        email = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient_email]
        )
        email.attach_alternative(html_content, "text/html")
        email.send()

        return {'status': 'success', 'recipient': recipient_email}

    except Exception as exc:
        # Retry on failure
        raise self.retry(exc=exc, countdown=300)  # Retry after 5 minutes
```

## Common Context Variables

### Global Variables (Available in all templates)
- `frontend_url` - Base URL for the frontend application

### User-Related
- `user.first_name` - User's first name
- `user.email` - User's email address
- `customer.first_name` - Customer's first name

### Transaction-Related
- `transaction.transaction_number` - Unique transaction ID
- `transaction.amount` - Total transaction amount
- `transaction.created_at` - Transaction timestamp
- `transaction.status` - Transaction status

### Agent-Related
- `agent.code` - Agent's unique referral code
- `agent.user.first_name` - Agent's first name
- `agent.total_commissions` - Total commissions earned
- `agent.pending_payout` - Current pending payout

### Subscription-Related
- `subscription.plan.name` - Subscription plan name
- `subscription.customer` - Customer object
- `subscription.amount` - Subscription amount
- `subscription.current_period_end` - End of current period

### Commission-Related
- `commission.amount` - Commission amount
- `commission.level` - Commission level (1, 2, 3)
- `commission.rate` - Commission rate percentage

## Testing

### Run Template Tests

```bash
cd /mnt/d/scripts_path/reanalytics/backend
python test_email_templates_temporal.py
```

### Test Individual Template

```python
from django.template.loader import render_to_string

context = {
    'user': {'first_name': 'Test'},
    'verification_url': 'https://example.com/verify/123',
    'frontend_url': 'https://reanalytics.com',
}

html = render_to_string('emails/welcome.html', context)
print(html)
```

## Customization

### Modify Brand Colors

Edit `templates/emails/base.html` CSS:

```css
/* Brand colors */
.primary-color { color: #3b4cca; }
.secondary-color { color: #f9ed32; }
.accent-pink { color: #ff1f8f; }
.accent-green { color: #00d084; }
```

### Add New Template

1. Create HTML template: `templates/emails/new_template.html`
2. Extend base: `{% extends "emails/base.html" %}`
3. Add content block: `{% block content %}...{% endblock %}`
4. Create text version: `templates/emails/new_template.txt`
5. Add test context to `test_email_templates_temporal.py`

## Troubleshooting

### Template Not Found
- Check file path: `templates/emails/template_name.html`
- Verify template directory in `settings.py` TEMPLATES config

### Context Variable Missing
- Use default filter: `{{ variable|default:"fallback" }}`
- Check context dictionary keys

### Email Not Sending
- Verify SMTP settings in `settings.py`
- Check Celery worker is running
- Review logs: `logs/celery.log`

### Styling Issues
- Test in multiple email clients
- Use inline styles for email client compatibility
- Avoid complex CSS (flexbox, grid)

## Best Practices

1. **Always test both HTML and text versions**
2. **Provide meaningful defaults** for all context variables
3. **Use absolute URLs** (never relative paths)
4. **Keep subject lines under 50 characters**
5. **Test on mobile devices** (60% of emails opened on mobile)
6. **Include clear call-to-action buttons**
7. **Respect user preferences** for email frequency
8. **Monitor bounce rates** and deliverability

## Email Subjects Reference

| Template | Recommended Subject |
|----------|-------------------|
| welcome | Welcome to ReAnalytics & Consulting |
| email_verification | Verify Your Email Address |
| password_reset | Reset Your Password |
| transaction_confirmation | Transaction Confirmation - Order #{{ transaction_number }} |
| commission_notification | You Earned a Commission! |
| payment_receipt | Commission Payment Receipt |
| subscription_renewed | Subscription Renewed Successfully |
| subscription_reminder | Your Subscription Renews in {{ days }} Days |
| subscription_cancelled | Subscription Cancellation Confirmed |
| dunning_reminder_1 | Payment Issue - Please Update Payment Method |
| dunning_reminder_2 | Second Notice: Payment Required |
| dunning_reminder_3 | Urgent: Service Interruption Warning |
| dunning_reminder_4 | Final Warning: Account Suspension Imminent |
| dunning_reminder_5 | Account Suspended - Payment Required |
| agent_approved | Congratulations! Agent Application Approved |
| agent_rejected | Agent Application Update |
| system_alert | {{ alert_level }}: {{ alert_title }} |

## Support

- **Documentation:** `templates/emails/README.md`
- **Test Script:** `test_email_templates_temporal.py`
- **Technical Support:** tech@reanalytics.com

---

**Last Updated:** 2024-11-21
**Version:** 1.0.0
**Maintainer:** ReAnalytics Development Team
