"""Audit app configuration."""
from django.apps import AppConfig


class AuditConfig(AppConfig):
    """Configuration for audit application."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.audit'
    verbose_name = 'Audit Logging'

    def ready(self):
        """Import signal handlers when app is ready."""
        import apps.audit.signals  # noqa
