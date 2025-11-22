"""
Tests for audit logging functionality.

Comprehensive test suite for audit logging system.
"""
from django.test import TestCase, RequestFactory
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

from apps.audit.models import AuditLog, DataAccessLog
from apps.audit.services import AuditLogger
from apps.audit.utils import (
    get_client_ip,
    compute_diff,
    sanitize_sensitive_data,
    is_suspicious_activity,
)

User = get_user_model()


class AuditLogModelTests(TestCase):
    """Test AuditLog model functionality."""

    def setUp(self):
        """Set up test fixtures."""
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )

    def test_create_audit_log(self):
        """Test creating an audit log."""
        log = AuditLog.objects.create(
            user=self.user,
            user_email=self.user.email,
            action='user.login',
            severity='info',
        )

        self.assertIsNotNone(log.id)
        self.assertEqual(log.action, 'user.login')
        self.assertEqual(log.user, self.user)

    def test_audit_log_immutability(self):
        """Test that audit logs cannot be modified."""
        log = AuditLog.objects.create(
            user=self.user,
            action='user.login',
        )

        # Try to modify
        log.action = 'user.logout'

        with self.assertRaises(ValueError):
            log.save()

    def test_get_change_summary(self):
        """Test change summary generation."""
        log = AuditLog.objects.create(
            user=self.user,
            action='user.updated',
            changes={
                'email': {'old': 'old@example.com', 'new': 'new@example.com'},
                'name': {'old': 'Old Name', 'new': 'New Name'},
            }
        )

        summary = log.get_change_summary()
        self.assertIn('email:', summary)
        self.assertIn('name:', summary)


class AuditLoggerTests(TestCase):
    """Test AuditLogger service."""

    def setUp(self):
        """Set up test fixtures."""
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )
        self.factory = RequestFactory()

    def test_log_simple_action(self):
        """Test logging a simple action."""
        log = AuditLogger.log(
            action='user.login',
            user=self.user,
        )

        self.assertIsNotNone(log)
        self.assertEqual(log.action, 'user.login')
        self.assertEqual(log.user, self.user)

    def test_log_with_request_context(self):
        """Test logging with request context."""
        request = self.factory.get('/test/')
        request.user = self.user
        request.META['HTTP_USER_AGENT'] = 'Test Browser'

        log = AuditLogger.log(
            action='user.login',
            user=self.user,
            request=request,
        )

        self.assertEqual(log.user_agent, 'Test Browser')
        self.assertEqual(log.request_path, '/test/')

    def test_log_with_changes(self):
        """Test logging with change tracking."""
        old_values = {'status': 'pending', 'amount': 100.00}
        new_values = {'status': 'approved', 'amount': 150.00}

        log = AuditLogger.log(
            action='commission.approved',
            user=self.user,
            old_values=old_values,
            new_values=new_values,
        )

        self.assertEqual(len(log.changes), 2)
        self.assertIn('status', log.changes)
        self.assertIn('amount', log.changes)

    def test_sanitize_sensitive_data(self):
        """Test sensitive data sanitization."""
        data = {
            'email': 'test@example.com',
            'password': 'secret123',
            'api_key': 'abc123',
        }

        log = AuditLogger.log(
            action='user.created',
            new_values=data,
        )

        self.assertEqual(log.new_values['password'], '***REDACTED***')
        self.assertEqual(log.new_values['api_key'], '***REDACTED***')
        self.assertEqual(log.new_values['email'], 'test@example.com')


class UtilityFunctionTests(TestCase):
    """Test utility functions."""

    def test_get_client_ip_direct(self):
        """Test IP extraction from direct connection."""
        factory = RequestFactory()
        request = factory.get('/')
        request.META['REMOTE_ADDR'] = '192.168.1.1'

        ip = get_client_ip(request)
        self.assertEqual(ip, '192.168.1.1')

    def test_get_client_ip_proxy(self):
        """Test IP extraction through proxy."""
        factory = RequestFactory()
        request = factory.get('/')
        request.META['HTTP_X_FORWARDED_FOR'] = '203.0.113.1, 198.51.100.1'

        ip = get_client_ip(request)
        self.assertEqual(ip, '203.0.113.1')  # First IP in chain

    def test_compute_diff(self):
        """Test change computation."""
        old = {'name': 'John', 'age': 30, 'city': 'NYC'}
        new = {'name': 'John', 'age': 31, 'city': 'LA'}

        diff = compute_diff(old, new)

        self.assertEqual(len(diff), 2)
        self.assertIn('age', diff)
        self.assertIn('city', diff)
        self.assertEqual(diff['age']['old'], 30)
        self.assertEqual(diff['age']['new'], 31)

    def test_sanitize_sensitive_data(self):
        """Test sensitive data sanitization."""
        data = {
            'username': 'john',
            'password': 'secret',
            'token': 'abc123',
            'email': 'john@example.com',
        }

        sanitized = sanitize_sensitive_data(data)

        self.assertEqual(sanitized['password'], '***REDACTED***')
        self.assertEqual(sanitized['token'], '***REDACTED***')
        self.assertEqual(sanitized['username'], 'john')

    def test_is_suspicious_activity_brute_force(self):
        """Test detection of brute force attacks."""
        user = User.objects.create_user(
            email='test@example.com',
            password='testpass'
        )

        # Create multiple failed login attempts
        for i in range(6):
            AuditLog.objects.create(
                user_email=user.email,
                action='user.login_failed',
                timestamp=timezone.now(),
            )

        factory = RequestFactory()
        request = factory.get('/')

        # Should detect as suspicious
        is_suspicious = is_suspicious_activity(user, 'user.login_failed', request)
        self.assertTrue(is_suspicious)


class DataAccessLogTests(TestCase):
    """Test data access logging."""

    def setUp(self):
        """Set up test fixtures."""
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )

    def test_create_data_access_log(self):
        """Test creating a data access log."""
        log = DataAccessLog.objects.create(
            user=self.user,
            user_email=self.user.email,
            resource_type='customer',
            resource_id='123',
            access_type='view',
            fields_accessed=['ssn', 'bank_account'],
            reason='Customer support request',
        )

        self.assertIsNotNone(log.id)
        self.assertEqual(log.access_type, 'view')
        self.assertEqual(len(log.fields_accessed), 2)

    def test_data_access_log_immutability(self):
        """Test that data access logs cannot be modified."""
        log = DataAccessLog.objects.create(
            user=self.user,
            resource_type='customer',
            resource_id='123',
            access_type='view',
        )

        log.access_type = 'export'

        with self.assertRaises(ValueError):
            log.save()
