"""
Management command to seed default commission configuration
"""

from django.core.management.base import BaseCommand
from apps.commissions.models import CommissionConfigGlobal


class Command(BaseCommand):
    help = 'Seed default global commission configuration'

    def handle(self, *args, **options):
        self.stdout.write('Seeding commission configuration...')

        # Default commission rates
        commission_configs = [
            {
                'config_name': 'default',
                'level': 1,
                'commission_type': 'percentage',
                'commission_value': 10.0000,  # 10%
            },
            {
                'config_name': 'default',
                'level': 2,
                'commission_type': 'percentage',
                'commission_value': 5.0000,  # 5%
            },
            {
                'config_name': 'default',
                'level': 3,
                'commission_type': 'percentage',
                'commission_value': 2.0000,  # 2%
            },
        ]

        created_count = 0

        for config in commission_configs:
            obj, created = CommissionConfigGlobal.objects.get_or_create(
                config_name=config['config_name'],
                level=config['level'],
                is_current=True,
                defaults={
                    'commission_type': config['commission_type'],
                    'commission_value': config['commission_value'],
                    'change_reason': 'Initial seed'
                }
            )
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Created: Level {config["level"]} = {config["commission_value"]}%'
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'\nCommission configuration seeded successfully!'
                f'\nCreated: {created_count} configs'
            )
        )
