"""
Test Email Templates - ReAnalytics & Consulting

This script provides example context dictionaries and test rendering for all email templates.
Run this to verify templates render correctly with sample data.

Usage:
    python test_email_templates_temporal.py
"""

from datetime import datetime, timedelta
from django.template.loader import render_to_string
from django.conf import settings
import os
import sys

# Setup Django if running standalone
if __name__ == '__main__':
    # Add the project directory to the path
    project_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, project_dir)

    # Setup Django
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    import django
    django.setup()


# Test Context Dictionaries
TEST_CONTEXTS = {
    'welcome': {
        'user': {
            'first_name': 'John',
            'email': 'john.doe@example.com',
        },
        'verification_url': 'https://reanalytics.com/verify/abc123xyz789',
        'frontend_url': 'https://reanalytics.com',
    },

    'email_verification': {
        'user': {
            'first_name': 'Jane',
            'email': 'jane.smith@example.com',
        },
        'verification_url': 'https://reanalytics.com/verify/xyz789abc123',
        'expiration_hours': 24,
        'frontend_url': 'https://reanalytics.com',
    },

    'password_reset': {
        'user': {
            'first_name': 'Mike',
            'email': 'mike.johnson@example.com',
        },
        'reset_url': 'https://reanalytics.com/reset-password/token123456',
        'expiration_minutes': 30,
        'frontend_url': 'https://reanalytics.com',
    },

    'transaction_confirmation': {
        'transaction': {
            'transaction_number': 'TXN-2024-001234',
            'created_at': datetime.now(),
            'payment_method': 'Visa ending in 4242',
            'status': 'Completed',
            'amount': 299.99,
        },
        'customer': {
            'first_name': 'Sarah',
            'email': 'sarah.williams@example.com',
        },
        'items': [
            {
                'name': 'Python for Data Analytics',
                'description': 'Complete Python programming course for data analysis',
                'price': 149.99,
            },
            {
                'name': 'Advanced SQL Mastery',
                'description': 'Master advanced SQL techniques and database optimization',
                'price': 149.99,
            },
        ],
        'frontend_url': 'https://reanalytics.com',
    },

    'commission_notification': {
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
            'code': 'DAVID2024',
            'total_commissions': 1599.99,
            'pending_payout': 75.50,
            'total_paid': 1524.49,
            'payment_method': 'Bank Transfer',
        },
        'dashboard_url': 'https://reanalytics.com',
        'frontend_url': 'https://reanalytics.com',
    },

    'payment_receipt': {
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
            'code': 'EMILY2024',
            'payment_method': 'Bank Transfer',
            'pending_payout': 25.00,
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
            {
                'transaction': {
                    'transaction_number': 'TXN-2024-003',
                },
                'level': 2,
                'amount': 14.99,
                'created_at': datetime.now() - timedelta(days=10),
            },
        ],
        'total_amount': 84.97,
        'dashboard_url': 'https://reanalytics.com',
        'frontend_url': 'https://reanalytics.com',
    },

    'subscription_renewed': {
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
    },

    'subscription_reminder': {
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
    },

    'subscription_cancelled': {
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
    },

    'dunning_reminder_1': {
        'subscription': {
            'customer': {
                'first_name': 'Mark',
            },
            'plan': {
                'name': 'Professional Plan',
            },
            'last_payment_attempt': datetime.now() - timedelta(days=2),
            'id': 'SUB-2024-9876',
        },
        'amount_due': 49.99,
        'days_overdue': 2,
        'update_payment_url': 'https://reanalytics.com/subscription/payment',
        'frontend_url': 'https://reanalytics.com',
    },

    'dunning_reminder_2': {
        'subscription': {
            'customer': {
                'first_name': 'Mark',
            },
            'plan': {
                'name': 'Professional Plan',
            },
            'last_payment_attempt': datetime.now() - timedelta(days=4),
            'id': 'SUB-2024-9876',
        },
        'amount_due': 49.99,
        'days_overdue': 4,
        'update_payment_url': 'https://reanalytics.com/subscription/payment',
        'frontend_url': 'https://reanalytics.com',
    },

    'dunning_reminder_3': {
        'subscription': {
            'customer': {
                'first_name': 'Mark',
            },
            'plan': {
                'name': 'Professional Plan',
            },
            'last_payment_attempt': datetime.now() - timedelta(days=8),
            'id': 'SUB-2024-9876',
        },
        'amount_due': 49.99,
        'days_overdue': 8,
        'update_payment_url': 'https://reanalytics.com/subscription/payment',
        'frontend_url': 'https://reanalytics.com',
    },

    'dunning_reminder_4': {
        'subscription': {
            'customer': {
                'first_name': 'Mark',
            },
            'plan': {
                'name': 'Professional Plan',
            },
            'last_payment_attempt': datetime.now() - timedelta(days=16),
            'id': 'SUB-2024-9876',
        },
        'amount_due': 49.99,
        'days_overdue': 16,
        'update_payment_url': 'https://reanalytics.com/subscription/payment',
        'frontend_url': 'https://reanalytics.com',
    },

    'dunning_reminder_5': {
        'subscription': {
            'customer': {
                'first_name': 'Mark',
            },
            'plan': {
                'name': 'Professional Plan',
            },
            'last_payment_attempt': datetime.now() - timedelta(days=32),
            'suspended_at': datetime.now(),
            'id': 'SUB-2024-9876',
        },
        'amount_due': 49.99,
        'days_overdue': 32,
        'update_payment_url': 'https://reanalytics.com/subscription/payment',
        'frontend_url': 'https://reanalytics.com',
    },

    'agent_approved': {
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
    },

    'agent_rejected': {
        'customer': {
            'first_name': 'Chris',
        },
        'reason': 'Insufficient experience in data analytics field. We recommend completing more courses and building your professional network before reapplying.',
        'reapply_date': datetime.now() + timedelta(days=90),
        'frontend_url': 'https://reanalytics.com',
    },

    'system_alert': {
        'alert_title': 'Database Connection Error',
        'alert_level': 'error',
        'message': 'The primary database connection has failed. System is currently using backup connection.',
        'details': {
            'source': 'Database Monitor',
            'environment': 'Production',
            'severity': 'High',
            'affected_users': '0 (backup active)',
            'affected_services': 'Primary Database',
            'estimated_resolution': '30 minutes',
            'error_message': 'Connection timeout after 30 seconds',
            'stack_trace': 'Traceback (most recent call last):\n  File "db.py", line 123, in connect\n    conn = psycopg2.connect(...)\npsycopg2.OperationalError: timeout',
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
    },
}


def test_template_rendering(template_name, context):
    """Test rendering a single template with both HTML and text versions."""
    print(f"\n{'='*80}")
    print(f"Testing: {template_name}")
    print('='*80)

    try:
        # Test HTML version
        html_template = f'emails/{template_name}.html'
        html_content = render_to_string(html_template, context)
        print(f"✓ HTML template rendered successfully ({len(html_content)} characters)")

        # Test text version
        text_template = f'emails/{template_name}.txt'
        text_content = render_to_string(text_template, context)
        print(f"✓ Text template rendered successfully ({len(text_content)} characters)")

        return True

    except Exception as e:
        print(f"✗ Error rendering {template_name}: {str(e)}")
        return False


def test_all_templates():
    """Test all email templates with their respective contexts."""
    print("\n" + "="*80)
    print("ReAnalytics Email Templates - Test Suite")
    print("="*80)

    results = {}
    for template_name, context in TEST_CONTEXTS.items():
        results[template_name] = test_template_rendering(template_name, context)

    # Print summary
    print("\n" + "="*80)
    print("Test Summary")
    print("="*80)

    passed = sum(1 for result in results.values() if result)
    total = len(results)

    for template_name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {template_name}")

    print("\n" + "-"*80)
    print(f"Total: {passed}/{total} templates passed")
    print("="*80 + "\n")

    return passed == total


def save_sample_output(template_name='welcome'):
    """Save a sample HTML output for visual inspection."""
    context = TEST_CONTEXTS.get(template_name, {})
    html_content = render_to_string(f'emails/{template_name}.html', context)

    output_dir = os.path.join(os.path.dirname(__file__), 'templates', 'emails', 'samples')
    os.makedirs(output_dir, exist_ok=True)

    output_file = os.path.join(output_dir, f'{template_name}_sample.html')
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html_content)

    print(f"\n✓ Sample output saved to: {output_file}")
    print(f"  Open this file in a browser to preview the email.")

    return output_file


if __name__ == '__main__':
    # Test all templates
    success = test_all_templates()

    # Save sample outputs for visual inspection
    print("\n" + "="*80)
    print("Generating Sample Outputs")
    print("="*80)

    sample_templates = ['welcome', 'transaction_confirmation', 'agent_approved']
    for template_name in sample_templates:
        try:
            save_sample_output(template_name)
        except Exception as e:
            print(f"✗ Error saving {template_name}: {str(e)}")

    # Exit with appropriate code
    sys.exit(0 if success else 1)
