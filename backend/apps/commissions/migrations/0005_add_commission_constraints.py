"""
Migration to add database constraints for commission data integrity and race condition protection.

This migration adds:
1. Unique constraint to prevent duplicate commissions for same transaction/agent/level
2. Check constraints to ensure commission amounts and rates are non-negative
3. Index for faster duplicate detection
"""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('commissions', '0004_remove_commission_commissions_agent_i_9abeeb_idx_and_more'),
    ]

    operations = [
        # Add unique constraint to prevent duplicate commissions
        # This provides database-level protection against race conditions
        migrations.AddConstraint(
            model_name='commission',
            constraint=models.UniqueConstraint(
                fields=['transaction', 'agent', 'level'],
                name='unique_commission_per_transaction_agent_level',
                violation_error_message='Commission already exists for this transaction, agent, and level'
            ),
        ),

        # Add check constraint for commission_amount (must be >= 0)
        migrations.AddConstraint(
            model_name='commission',
            constraint=models.CheckConstraint(
                check=models.Q(commission_amount__gte=0),
                name='commission_amount_non_negative',
                violation_error_message='Commission amount cannot be negative'
            ),
        ),

        # Add check constraint for commission_rate (must be >= 0 and <= 100)
        migrations.AddConstraint(
            model_name='commission',
            constraint=models.CheckConstraint(
                check=models.Q(commission_rate__gte=0) & models.Q(commission_rate__lte=100),
                name='commission_rate_valid_range',
                violation_error_message='Commission rate must be between 0 and 100'
            ),
        ),

        # Add check constraint for CommissionPayment total_amount (must be > 0)
        migrations.AddConstraint(
            model_name='commissionpayment',
            constraint=models.CheckConstraint(
                check=models.Q(total_amount__gt=0),
                name='payment_amount_positive',
                violation_error_message='Payment amount must be greater than zero'
            ),
        ),

        # Add index for faster commission duplicate detection during calculation
        # This speeds up the check in calculate_commission service
        migrations.AddIndex(
            model_name='commission',
            index=models.Index(
                fields=['transaction', 'agent', 'level', 'status'],
                name='comm_txn_agent_level_status_idx'
            ),
        ),

        # Add index for payment lookup by agent and status
        migrations.AddIndex(
            model_name='commissionpayment',
            index=models.Index(
                fields=['agent', 'status', 'created_at'],
                name='payment_agent_status_created_idx'
            ),
        ),
    ]
