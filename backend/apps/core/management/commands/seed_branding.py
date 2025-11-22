"""
Management command to seed default branding configuration
"""

from django.core.management.base import BaseCommand
from apps.core.models import SystemBranding


class Command(BaseCommand):
    help = 'Seed default branding configuration for ReAnalytics & Consulting'

    def handle(self, *args, **options):
        self.stdout.write('Seeding branding configuration...')

        branding_data = [
            ('company_name', 'ReAnalytics & Consulting', 'text'),
            ('company_short_name', 'ReAnalytics', 'text'),
            ('primary_color', '#3b4cca', 'colors'),
            ('secondary_color', '#f9ed32', 'colors'),
            ('accent_color_1', '#ff1f8f', 'colors'),
            ('accent_color_2', '#00d084', 'colors'),
            ('logo_url', '/static/images/logo.png', 'logos'),
            ('favicon_url', '/static/images/favicon.ico', 'logos'),
            ('theme_mode', 'light', 'theme'),
        ]

        created_count = 0
        updated_count = 0

        for config_key, config_value, category in branding_data:
            obj, created = SystemBranding.objects.update_or_create(
                config_key=config_key,
                defaults={
                    'config_value': config_value,
                    'category': category,
                    'is_active': True,
                }
            )
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created: {config_key} = {config_value}')
                )
            else:
                updated_count += 1
                self.stdout.write(
                    self.style.WARNING(f'Updated: {config_key} = {config_value}')
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'\nBranding configuration seeded successfully!'
                f'\nCreated: {created_count}, Updated: {updated_count}'
            )
        )
