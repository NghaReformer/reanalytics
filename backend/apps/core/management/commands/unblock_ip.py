"""
Django management command to unblock IP addresses.

Usage:
    python manage.py unblock_ip 192.168.1.100
    python manage.py unblock_ip 192.168.1.100 10.0.0.5 --verbose
"""

from django.core.management.base import BaseCommand, CommandError
from apps.core.throttling import unblock_ip


class Command(BaseCommand):
    help = 'Unblock one or more IP addresses that have been blocked due to failed login attempts'

    def add_arguments(self, parser):
        parser.add_argument(
            'ip_addresses',
            nargs='+',
            type=str,
            help='One or more IP addresses to unblock'
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Verbose output'
        )

    def handle(self, *args, **options):
        ip_addresses = options['ip_addresses']
        verbose = options['verbose']

        self.stdout.write(self.style.WARNING(
            f'Attempting to unblock {len(ip_addresses)} IP address(es)...'
        ))

        unblocked_count = 0
        not_blocked_count = 0

        for ip in ip_addresses:
            was_blocked = unblock_ip(ip)

            if was_blocked:
                unblocked_count += 1
                self.stdout.write(self.style.SUCCESS(
                    f'✓ Successfully unblocked IP: {ip}'
                ))
            else:
                not_blocked_count += 1
                if verbose:
                    self.stdout.write(self.style.WARNING(
                        f'• IP was not blocked: {ip}'
                    ))

        # Summary
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS(
            f'Summary: {unblocked_count} unblocked, {not_blocked_count} were not blocked'
        ))

        if unblocked_count > 0:
            self.stdout.write(self.style.SUCCESS(
                'IP addresses have been unblocked and can now access the API.'
            ))
