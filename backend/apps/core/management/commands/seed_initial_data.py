from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.core.models import SystemBranding, SystemConfig
from apps.commissions.models import CommissionConfigGlobal


class Command(BaseCommand):
    help = 'Seed initial branding and configuration data for ReAnalytics & Consulting'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Seeding initial data...'))

        # Load/create SystemBranding using singleton pattern
        branding = SystemBranding.load()
        self.stdout.write(self.style.SUCCESS('✓ SystemBranding loaded/created (with ReAnalytics colors)'))

        # Load/create SystemConfig using singleton pattern
        config = SystemConfig.load()
        self.stdout.write(self.style.SUCCESS('✓ SystemConfig loaded/created (with default settings)'))

        # Create Global Commission Configurations
        now = timezone.now()
        commission_configs = [
            {
                'level': 1,
                'commission_value': 10.0000,
                'commission_type': 'percentage',
            },
            {
                'level': 2,
                'commission_value': 5.0000,
                'commission_type': 'percentage',
            },
            {
                'level': 3,
                'commission_value': 2.0000,
                'commission_type': 'percentage',
            },
        ]
        
        for config_data in commission_configs:
            config, created = CommissionConfigGlobal.objects.get_or_create(
                level=config_data['level'],
                is_current=True,
                defaults={
                    'commission_value': config_data['commission_value'],
                    'commission_type': config_data['commission_type'],
                    'effective_from': now,
                    'notes': f"Initial commission configuration for level {config_data['level']}",
                }
            )
            
            if created:
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✓ Created CommissionConfigGlobal Level {config_data["level"]}: '
                        f'{config_data["commission_value"]}%'
                    )
                )
            else:
                self.stdout.write(
                    self.style.WARNING(
                        f'→ CommissionConfigGlobal Level {config_data["level"]} already exists'
                    )
                )

        self.stdout.write(self.style.SUCCESS('\n✅ Initial data seeding completed!'))
        self.stdout.write(self.style.SUCCESS('\n═══════════════════════════════════════════════════════'))
        self.stdout.write(self.style.SUCCESS('   ReAnalytics & Consulting Platform Ready   '))
        self.stdout.write(self.style.SUCCESS('═══════════════════════════════════════════════════════'))
        self.stdout.write(self.style.SUCCESS('\nCompany Colors:'))
        self.stdout.write('  • Primary: #3b4cca (Blue)')
        self.stdout.write('  • Secondary: #f9ed32 (Yellow)')
        self.stdout.write('  • Accent 1: #ff1f8f (Pink)')
        self.stdout.write('  • Accent 2: #00d084 (Green)')
        self.stdout.write(self.style.SUCCESS('\nCommission Rates:'))
        self.stdout.write('  • Level 1 (Direct): 10%')
        self.stdout.write('  • Level 2: 5%')
        self.stdout.write('  • Level 3: 2%')
        self.stdout.write(self.style.SUCCESS('\nPayment Settings:'))
        self.stdout.write('  • Minimum Payout: $10')
        self.stdout.write('  • Payment Frequency: Weekly')
        self.stdout.write(self.style.SUCCESS('\nNext Steps:'))
        self.stdout.write('  1. Create superuser:')
        self.stdout.write('     docker-compose exec backend python manage.py createsuperuser')
        self.stdout.write('  2. Access admin panel:')
        self.stdout.write('     http://localhost:8002/admin')
        self.stdout.write('  3. Access API documentation:')
        self.stdout.write('     http://localhost:8002/api/schema/swagger-ui/')
        self.stdout.write(self.style.SUCCESS('\n═══════════════════════════════════════════════════════\n'))
