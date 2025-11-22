"""
Custom filters for audit log admin interface.

Provides advanced filtering options for audit logs.
"""
from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from datetime import timedelta


class AuditActionFilter(admin.SimpleListFilter):
    """Filter audit logs by action category."""

    title = _('Action Category')
    parameter_name = 'action_category'

    def lookups(self, request, model_admin):
        """Return filter options."""
        return (
            ('user', _('User Actions')),
            ('agent', _('Agent Actions')),
            ('customer', _('Customer Actions')),
            ('transaction', _('Transaction Actions')),
            ('commission', _('Commission Actions')),
            ('payment', _('Payment Actions')),
            ('payout', _('Payout Actions')),
            ('subscription', _('Subscription Actions')),
            ('admin', _('Admin Actions')),
            ('security', _('Security Events')),
            ('system', _('System Events')),
        )

    def queryset(self, request, queryset):
        """Filter queryset based on selected category."""
        if self.value():
            return queryset.filter(action__startswith=f'{self.value()}.')
        return queryset


class AuditSeverityFilter(admin.SimpleListFilter):
    """Filter audit logs by severity."""

    title = _('Severity')
    parameter_name = 'severity'

    def lookups(self, request, model_admin):
        """Return severity options."""
        return (
            ('critical', _('Critical')),
            ('error', _('Error')),
            ('warning', _('Warning')),
            ('info', _('Info')),
        )

    def queryset(self, request, queryset):
        """Filter by severity."""
        if self.value():
            return queryset.filter(severity=self.value())
        return queryset


class AuditSuccessFilter(admin.SimpleListFilter):
    """Filter audit logs by success/failure."""

    title = _('Status')
    parameter_name = 'success'

    def lookups(self, request, model_admin):
        """Return status options."""
        return (
            ('1', _('Successful')),
            ('0', _('Failed')),
        )

    def queryset(self, request, queryset):
        """Filter by success status."""
        if self.value() == '1':
            return queryset.filter(success=True)
        elif self.value() == '0':
            return queryset.filter(success=False)
        return queryset


class AuditReviewedFilter(admin.SimpleListFilter):
    """Filter audit logs by review status."""

    title = _('Review Status')
    parameter_name = 'reviewed'

    def lookups(self, request, model_admin):
        """Return review status options."""
        return (
            ('1', _('Reviewed')),
            ('0', _('Not Reviewed')),
        )

    def queryset(self, request, queryset):
        """Filter by review status."""
        if self.value() == '1':
            return queryset.filter(reviewed=True)
        elif self.value() == '0':
            return queryset.filter(reviewed=False)
        return queryset


class DateRangeFilter(admin.SimpleListFilter):
    """Filter audit logs by date range."""

    title = _('Date Range')
    parameter_name = 'date_range'

    def lookups(self, request, model_admin):
        """Return date range options."""
        return (
            ('today', _('Today')),
            ('yesterday', _('Yesterday')),
            ('week', _('Last 7 days')),
            ('month', _('Last 30 days')),
            ('quarter', _('Last 90 days')),
            ('year', _('Last year')),
        )

    def queryset(self, request, queryset):
        """Filter by date range."""
        now = timezone.now()

        if self.value() == 'today':
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            return queryset.filter(timestamp__gte=start)

        elif self.value() == 'yesterday':
            yesterday = now - timedelta(days=1)
            start = yesterday.replace(hour=0, minute=0, second=0, microsecond=0)
            end = now.replace(hour=0, minute=0, second=0, microsecond=0)
            return queryset.filter(timestamp__gte=start, timestamp__lt=end)

        elif self.value() == 'week':
            start = now - timedelta(days=7)
            return queryset.filter(timestamp__gte=start)

        elif self.value() == 'month':
            start = now - timedelta(days=30)
            return queryset.filter(timestamp__gte=start)

        elif self.value() == 'quarter':
            start = now - timedelta(days=90)
            return queryset.filter(timestamp__gte=start)

        elif self.value() == 'year':
            start = now - timedelta(days=365)
            return queryset.filter(timestamp__gte=start)

        return queryset
