# ReAnalytics Email Templates Documentation

This directory contains comprehensive HTML and plain text email templates for the ReAnalytics & Consulting platform.

## Directory Structure

```
templates/emails/
├── base.html                      # Base HTML template with branding
├── base.txt                       # Base plain text template
├── welcome.html                   # Welcome email (HTML)
├── welcome.txt                    # Welcome email (text)
├── email_verification.html        # Email verification (HTML)
├── email_verification.txt         # Email verification (text)
├── password_reset.html            # Password reset (HTML)
├── password_reset.txt             # Password reset (text)
├── transaction_confirmation.html  # Transaction confirmation (HTML)
├── transaction_confirmation.txt   # Transaction confirmation (text)
├── commission_notification.html   # Commission earned (HTML)
├── commission_notification.txt    # Commission earned (text)
├── payment_receipt.html           # Payment receipt (HTML)
├── payment_receipt.txt            # Payment receipt (text)
├── subscription_renewed.html      # Subscription renewed (HTML)
├── subscription_renewed.txt       # Subscription renewed (text)
├── subscription_reminder.html     # Subscription reminder (HTML)
├── subscription_reminder.txt      # Subscription reminder (text)
├── subscription_cancelled.html    # Subscription cancelled (HTML)
├── subscription_cancelled.txt     # Subscription cancelled (text)
├── dunning_reminder_1.html        # Dunning level 1 - gentle (HTML)
├── dunning_reminder_1.txt         # Dunning level 1 - gentle (text)
├── dunning_reminder_2.html        # Dunning level 2 - second notice (HTML)
├── dunning_reminder_2.txt         # Dunning level 2 - second notice (text)
├── dunning_reminder_3.html        # Dunning level 3 - urgent (HTML)
├── dunning_reminder_3.txt         # Dunning level 3 - urgent (text)
├── dunning_reminder_4.html        # Dunning level 4 - final warning (HTML)
├── dunning_reminder_4.txt         # Dunning level 4 - final warning (text)
├── dunning_reminder_5.html        # Dunning level 5 - suspended (HTML)
├── dunning_reminder_5.txt         # Dunning level 5 - suspended (text)
├── agent_approved.html            # Agent approval (HTML)
├── agent_approved.txt             # Agent approval (text)
├── agent_rejected.html            # Agent rejection (HTML)
├── agent_rejected.txt             # Agent rejection (text)
├── system_alert.html              # System alerts (HTML)
├── system_alert.txt               # System alerts (text)
└── README.md                      # This file
```

## Design System

### Brand Colors
- **Primary:** #3b4cca (Blue)
- **Secondary:** #f9ed32 (Yellow)
- **Accent 1:** #ff1f8f (Pink)
- **Accent 2:** #00d084 (Green)

### Typography
- **Font Family:** Arial, Helvetica, sans-serif
- **Heading 1:** 24px
- **Heading 2:** 20px
- **Body Text:** 16px
- **Small Text:** 14px

### Responsive Design
- **Max Width:** 600px
- **Mobile Breakpoint:** 600px
- **Touch Target Size:** Minimum 44px

## Template Usage

### Using Templates in Django

```python
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

def send_welcome_email(user, verification_url):
    context = {
        'user': user,
        'verification_url': verification_url,
        'frontend_url': settings.FRONTEND_URL,
    }

    # Render both HTML and text versions
    html_content = render_to_string('emails/welcome.html', context)
    text_content = render_to_string('emails/welcome.txt', context)

    # Create email
    email = EmailMultiAlternatives(
        subject='Welcome to ReAnalytics & Consulting',
        body=text_content,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email]
    )
    email.attach_alternative(html_content, "text/html")
    email.send()
```

### Using Templates with Celery Tasks

```python
from apps.notifications.tasks import send_email_notification

# Send welcome email
send_email_notification.delay(
    recipient_email=user.email,
    subject='Welcome to ReAnalytics & Consulting',
    template_name='welcome',
    context={
        'user': user,
        'verification_url': verification_url,
    }
)
```

## Test Context Dictionaries

### Welcome Email

```python
context = {
    'user': {
        'first_name': 'John',
        'email': 'john@example.com',
    },
    'verification_url': 'https://reanalytics.com/verify/abc123',
    'frontend_url': 'https://reanalytics.com',
}
```

### Email Verification

```python
context = {
    'user': {
        'first_name': 'Jane',
        'email': 'jane@example.com',
    },
    'verification_url': 'https://reanalytics.com/verify/xyz789',
    'expiration_hours': 24,
    'frontend_url': 'https://reanalytics.com',
}
```

### Password Reset

```python
context = {
    'user': {
        'first_name': 'Mike',
        'email': 'mike@example.com',
    },
    'reset_url': 'https://reanalytics.com/reset-password/token123',
    'expiration_minutes': 30,
    'frontend_url': 'https://reanalytics.com',
}
```

### Transaction Confirmation

```python
context = {
    'transaction': {
        'transaction_number': 'TXN-2024-001234',
        'created_at': datetime.now(),
        'payment_method': 'Visa ending in 4242',
        'status': 'Completed',
        'amount': 299.99,
    },
    'customer': {
        'first_name': 'Sarah',
        'email': 'sarah@example.com',
    },
    'items': [
        {
            'name': 'Python for Data Analytics',
            'description': 'Complete Python programming course',
            'price': 149.99,
        },
        {
            'name': 'Advanced SQL Mastery',
            'description': 'Master advanced SQL techniques',
            'price': 149.99,
        },
    ],
    'frontend_url': 'https://reanalytics.com',
}
```

### Commission Notification

```python
context = {
    'commission': {
        'amount': 29.99,
        'level': 1,
        'rate': 20.0,
        'created_at': datetime.now(),
        'status': 'Pending',
    },
    'transaction': {
        'transaction_number': 'TXN-2024-001234',
        'amount': 149.99,
    },
    'agent': {
        'user': {
            'first_name': 'David',
        },
        'code': 'AGENT2024',
        'total_commissions': 1599.99,
        'pending_payout': 75.50,
        'total_paid': 1524.49,
        'payment_method': 'Bank Transfer',
    },
    'dashboard_url': 'https://reanalytics.com',
    'frontend_url': 'https://reanalytics.com',
}
```

### Payment Receipt

```python
context = {
    'payment': {
        'id': 'PAY-2024-5678',
        'created_at': datetime.now(),
        'period_start': datetime.now() - timedelta(days=30),
        'period_end': datetime.now(),
    },
    'agent': {
        'user': {
            'first_name': 'Emily',
        },
        'code': 'AGENT2024',
        'payment_method': 'Bank Transfer',
        'pending_payout': 0.00,
        'total_paid': 2500.00,
    },
    'commissions': [
        {
            'transaction': {
                'transaction_number': 'TXN-2024-001',
            },
            'level': 1,
            'amount': 29.99,
            'created_at': datetime.now() - timedelta(days=20),
        },
        {
            'transaction': {
                'transaction_number': 'TXN-2024-002',
            },
            'level': 1,
            'amount': 39.99,
            'created_at': datetime.now() - timedelta(days=15),
        },
    ],
    'total_amount': 69.98,
    'dashboard_url': 'https://reanalytics.com',
    'frontend_url': 'https://reanalytics.com',
}
```

### Subscription Renewed

```python
context = {
    'subscription': {
        'customer': {
            'first_name': 'Robert',
        },
        'current_period_start': datetime.now(),
        'current_period_end': datetime.now() + timedelta(days=30),
        'payment_method': 'Visa ending in 1234',
    },
    'plan': {
        'name': 'Professional Plan',
        'features': [
            'Unlimited access to all courses',
            'Download course materials',
            'Priority support',
            'Certificates of completion',
            'Access to exclusive webinars',
        ],
    },
    'amount': 49.99,
    'next_billing_date': datetime.now() + timedelta(days=30),
    'frontend_url': 'https://reanalytics.com',
}
```

### Subscription Reminder

```python
context = {
    'subscription': {
        'customer': {
            'first_name': 'Lisa',
        },
        'plan': {
            'name': 'Professional Plan',
            'features': [
                'Unlimited access to all courses',
                'Download course materials',
                'Priority support',
            ],
        },
        'current_period_end': datetime.now() + timedelta(days=7),
        'payment_method': 'Mastercard ending in 5678',
    },
    'days_until_renewal': 7,
    'amount': 49.99,
    'manage_url': 'https://reanalytics.com/subscription',
    'frontend_url': 'https://reanalytics.com',
}
```

### Subscription Cancelled

```python
context = {
    'subscription': {
        'customer': {
            'first_name': 'Tom',
        },
        'plan': {
            'name': 'Professional Plan',
        },
        'cancelled_at': datetime.now(),
    },
    'end_date': datetime.now() + timedelta(days=15),
    'feedback_url': 'https://reanalytics.com/feedback/subscription',
    'frontend_url': 'https://reanalytics.com',
}
```

### Dunning Reminders (All Levels)

```python
context = {
    'subscription': {
        'customer': {
            'first_name': 'Mark',
        },
        'plan': {
            'name': 'Professional Plan',
        },
        'last_payment_attempt': datetime.now() - timedelta(days=2),
        'suspended_at': datetime.now(),  # Only for level 5
        'id': 'SUB-2024-9876',
    },
    'amount_due': 49.99,
    'days_overdue': 2,  # Varies by level: 2, 4, 8, 16, 32
    'update_payment_url': 'https://reanalytics.com/subscription/payment',
    'frontend_url': 'https://reanalytics.com',
}
```

### Agent Approved

```python
context = {
    'agent': {
        'user': {
            'first_name': 'Alex',
        },
        'code': 'ALEX2024',
        'created_at': datetime.now(),
        'level': 'Standard',
        'payment_method': 'Bank Transfer',
    },
    'commission_rates': [
        {'level': 1, 'rate': 20.0},
        {'level': 2, 'rate': 10.0},
        {'level': 3, 'rate': 5.0},
    ],
    'dashboard_url': 'https://reanalytics.com',
    'frontend_url': 'https://reanalytics.com',
}
```

### Agent Rejected

```python
context = {
    'customer': {
        'first_name': 'Chris',
    },
    'reason': 'Insufficient experience in data analytics field. We recommend completing more courses and building your professional network before reapplying.',
    'reapply_date': datetime.now() + timedelta(days=90),
    'frontend_url': 'https://reanalytics.com',
}
```

### System Alert

```python
context = {
    'alert_title': 'Database Connection Error',
    'alert_level': 'error',  # Options: info, success, warning, error, critical
    'message': 'The primary database connection has failed. System is currently using backup connection.',
    'details': {
        'source': 'Database Monitor',
        'environment': 'Production',
        'severity': 'High',
        'affected_users': '0 (backup active)',
        'affected_services': 'Primary Database',
        'estimated_resolution': '30 minutes',
        'error_message': 'Connection timeout after 30 seconds',
        'stack_trace': 'Traceback (most recent call last):\n  File "db.py", line 123...',
        'action_required': 'Investigate primary database server immediately',
        'resolution_steps': [
            'Check database server status',
            'Review connection logs',
            'Verify network connectivity',
            'Restart database service if necessary',
            'Monitor backup connection performance',
        ],
    },
    'frontend_url': 'https://reanalytics.com',
}
```

## Testing Templates

### Test Script Example

Create a test file: `/mnt/d/scripts_path/reanalytics/backend/test_email_templates.py`

```python
from django.test import TestCase
from django.template.loader import render_to_string
from datetime import datetime, timedelta

class EmailTemplateTests(TestCase):
    def test_welcome_email(self):
        context = {
            'user': {'first_name': 'Test', 'email': 'test@example.com'},
            'verification_url': 'https://reanalytics.com/verify/test123',
            'frontend_url': 'https://reanalytics.com',
        }

        # Test HTML rendering
        html = render_to_string('emails/welcome.html', context)
        self.assertIn('Welcome to ReAnalytics', html)
        self.assertIn('Test', html)

        # Test text rendering
        text = render_to_string('emails/welcome.txt', context)
        self.assertIn('Welcome to ReAnalytics', text)
        self.assertIn('Test', text)

    def test_all_templates_render(self):
        """Test that all templates render without errors"""
        templates = [
            'welcome', 'email_verification', 'password_reset',
            'transaction_confirmation', 'commission_notification',
            'payment_receipt', 'subscription_renewed', 'subscription_reminder',
            'subscription_cancelled', 'dunning_reminder_1', 'dunning_reminder_2',
            'dunning_reminder_3', 'dunning_reminder_4', 'dunning_reminder_5',
            'agent_approved', 'agent_rejected', 'system_alert',
        ]

        for template_name in templates:
            with self.subTest(template=template_name):
                # Render with minimal context
                html = render_to_string(f'emails/{template_name}.html', {})
                self.assertIsNotNone(html)
```

## Best Practices

### 1. Always Provide Both Versions
- Every email should have both HTML and plain text versions
- Plain text is fallback for clients that don't support HTML

### 2. Context Variables
- Always provide default values: `{{ user.first_name|default:"there" }}`
- Handle missing values gracefully
- Use filters for formatting: `{{ amount|floatformat:2 }}`

### 3. URLs
- Always use absolute URLs, never relative
- Include protocol (https://)
- Make URLs clickable in plain text

### 4. Responsive Design
- Test on mobile devices
- Use large touch targets (44px minimum)
- Stack elements on small screens

### 5. Accessibility
- Use semantic HTML
- Provide alt text for images
- Maintain good color contrast

### 6. Testing
- Preview on multiple email clients
- Test all conditional logic
- Verify all links work
- Check spam score

## Email Client Compatibility

Tested and optimized for:
- Gmail (Desktop & Mobile)
- Outlook (2016, 2019, 365, Web)
- Apple Mail (macOS & iOS)
- Yahoo Mail
- Proton Mail
- Mobile clients (iOS Mail, Android Gmail)

## Localization

To add translations:
1. Wrap text in Django translation tags: `{% trans "Text" %}`
2. Generate translation files: `python manage.py makemessages`
3. Translate in `.po` files
4. Compile: `python manage.py compilemessages`

## Support

For questions or issues:
- Email: tech@reanalytics.com
- Docs: https://docs.reanalytics.com/email-templates
- Repo: Internal GitLab repository
