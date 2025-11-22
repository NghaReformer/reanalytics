"""
Celery configuration for ReAnalytics & Consulting
"""

import os
from celery import Celery
from celery.schedules import crontab

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('reanalytics')

# Load configuration from Django settings with CELERY_ prefix
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks from all installed apps
app.autodiscover_tasks()

# Celery Beat schedule for periodic tasks
app.conf.beat_schedule = {
    # === SUBSCRIPTION TASKS ===
    # Process subscription renewals every hour
    'process-subscription-renewals': {
        'task': 'apps.subscriptions.tasks.process_subscription_renewals',
        'schedule': crontab(minute=0),  # Every hour
        'options': {'queue': 'critical'}
    },

    # Send payment failure reminders daily at 10 AM
    'send-dunning-emails': {
        'task': 'apps.subscriptions.tasks.send_dunning_emails',
        'schedule': crontab(hour=10, minute=0),
        'options': {'queue': 'default'}
    },

    # Cancel expired subscriptions daily at 2 AM
    'cancel-expired-subscriptions': {
        'task': 'apps.subscriptions.tasks.cancel_expired_subscriptions',
        'schedule': crontab(hour=2, minute=0),
        'options': {'queue': 'default'}
    },

    # Send subscription renewal reminders daily at 9 AM
    'send-subscription-reminders': {
        'task': 'apps.subscriptions.tasks.send_subscription_reminders',
        'schedule': crontab(hour=9, minute=0),
        'options': {'queue': 'low'}
    },

    # === COMMISSION TASKS ===
    # Process pending commissions daily at 3 AM
    'process-pending-commissions': {
        'task': 'apps.commissions.tasks.process_pending_commissions',
        'schedule': crontab(hour=3, minute=0),
        'options': {'queue': 'default'}
    },

    # Process commission payments weekly (Monday 9 AM)
    'process-weekly-commission-payments': {
        'task': 'apps.commissions.tasks.process_weekly_commission_payments',
        'schedule': crontab(hour=9, minute=0, day_of_week=1),
        'options': {'queue': 'critical'}
    },

    # === TRANSACTION TASKS ===
    # Reconcile stale transactions daily at 4 AM
    'reconcile-transactions': {
        'task': 'apps.transactions.tasks.reconcile_transactions',
        'schedule': crontab(hour=4, minute=0),
        'options': {'queue': 'default'}
    },

    # === QUICKBOOKS TASKS ===
    # Sync pending transactions every 6 hours
    'sync-quickbooks-pending': {
        'task': 'apps.quickbooks.tasks.sync_pending_transactions',
        'schedule': crontab(minute=0, hour='*/6'),
        'options': {'queue': 'default'}
    },

    # Sync daily transactions at 11 PM
    'sync-quickbooks-daily': {
        'task': 'apps.quickbooks.tasks.sync_daily_transactions',
        'schedule': crontab(hour=23, minute=0),
        'options': {'queue': 'default'}
    },

    # Retry failed QuickBooks syncs daily at 5 AM
    'retry-failed-quickbooks-syncs': {
        'task': 'apps.quickbooks.tasks.retry_failed_syncs',
        'schedule': crontab(hour=5, minute=0),
        'options': {'queue': 'default'}
    },

    # Refresh QuickBooks OAuth token every hour
    'refresh-quickbooks-token': {
        'task': 'apps.quickbooks.tasks.refresh_quickbooks_token',
        'schedule': crontab(minute=30),  # Every hour at :30
        'options': {'queue': 'default'}
    },

    # === REPORTING TASKS ===
    # Update daily analytics at 1 AM
    'update-daily-analytics': {
        'task': 'apps.reports.tasks.update_daily_analytics',
        'schedule': crontab(hour=1, minute=0),
        'options': {'queue': 'default'}
    },

    # Generate agent performance daily at 2 AM
    'generate-agent-performance-daily': {
        'task': 'apps.reports.tasks.generate_agent_performance_daily',
        'schedule': crontab(hour=2, minute=0),
        'options': {'queue': 'default'}
    },

    # Generate monthly performance rollup on 1st of month at 3 AM
    'generate-agent-performance-monthly': {
        'task': 'apps.reports.tasks.generate_agent_performance_monthly',
        'schedule': crontab(hour=3, minute=0, day_of_month=1),
        'options': {'queue': 'default'}
    },

    # Generate executive dashboard every 6 hours
    'generate-executive-dashboard': {
        'task': 'apps.reports.tasks.generate_executive_dashboard',
        'schedule': crontab(minute=15, hour='*/6'),  # Every 6 hours at :15
        'options': {'queue': 'low'}
    },

    # === REFERRAL TASKS ===
    # Clean up old referral click data monthly (1st of month at 2 AM)
    'cleanup-old-referral-clicks': {
        'task': 'apps.referrals.tasks.cleanup_old_clicks',
        'schedule': crontab(hour=2, minute=30, day_of_month=1),
        'options': {'queue': 'low'}
    },

    # === IDEMPOTENCY TASKS ===
    # Clean up expired idempotency keys daily at 3 AM
    'cleanup-expired-idempotency-keys': {
        'task': 'apps.core.tasks.cleanup_expired_idempotency_keys',
        'schedule': crontab(hour=3, minute=0),
        'options': {'queue': 'low'}
    },

    # Clean up old idempotency keys weekly (Sunday at 4 AM)
    'cleanup-old-idempotency-keys': {
        'task': 'apps.core.tasks.cleanup_old_idempotency_keys',
        'schedule': crontab(hour=4, minute=0, day_of_week=0),
        'options': {'queue': 'low'}
    },
}

# Task routing configuration
app.conf.task_routes = {
    # Critical tasks - high priority queue
    'apps.commissions.tasks.calculate_transaction_commissions': {'queue': 'critical'},
    'apps.commissions.tasks.generate_commission_payment': {'queue': 'critical'},
    'apps.subscriptions.tasks.renew_subscription': {'queue': 'critical'},
    'apps.transactions.tasks.process_transaction_webhook': {'queue': 'critical'},

    # Default tasks - standard priority
    'apps.subscriptions.tasks.*': {'queue': 'default'},
    'apps.transactions.tasks.*': {'queue': 'default'},
    'apps.quickbooks.tasks.*': {'queue': 'default'},
    'apps.reports.tasks.*': {'queue': 'default'},

    # Low priority tasks - background processing
    'apps.users.tasks.send_email_task': {'queue': 'low'},
    'apps.users.tasks.send_bulk_email': {'queue': 'low'},
    'apps.commissions.tasks.send_commission_notification': {'queue': 'low'},
    'apps.commissions.tasks.send_payment_receipt_email': {'queue': 'low'},
}

# Task execution limits
app.conf.task_annotations = {
    # Commission tasks
    'apps.commissions.tasks.calculate_transaction_commissions': {
        'rate_limit': '100/m',  # Max 100 per minute
        'time_limit': 300,
        'soft_time_limit': 270,
    },
    'apps.commissions.tasks.process_pending_commissions': {
        'rate_limit': '10/h',  # Max 10 per hour
        'time_limit': 600,
    },

    # Subscription tasks
    'apps.subscriptions.tasks.renew_subscription': {
        'rate_limit': '200/m',  # Max 200 per minute
        'time_limit': 600,
    },
    'apps.subscriptions.tasks.process_subscription_renewals': {
        'rate_limit': '1/m',  # Max once per minute
        'time_limit': 1800,
    },

    # Email tasks
    'apps.users.tasks.send_email_task': {
        'rate_limit': '500/m',  # Max 500 emails per minute
        'time_limit': 180,
    },

    # QuickBooks tasks
    'apps.quickbooks.tasks.sync_transaction_to_quickbooks': {
        'rate_limit': '50/m',  # Max 50 per minute (API limits)
        'time_limit': 300,
    },

    # Reporting tasks
    'apps.reports.tasks.generate_agent_performance_daily': {
        'rate_limit': '1/m',  # Max once per minute
        'time_limit': 1800,
    },
}

@app.task(bind=True, ignore_result=True)
def debug_task(self):
    """Debug task for testing Celery configuration"""
    print(f'Request: {self.request!r}')
