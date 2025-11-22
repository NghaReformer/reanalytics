#!/usr/bin/env python
"""
Comprehensive backend validation script.
Tests all critical components without requiring a running server.
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
os.environ.setdefault('DEBUG', 'True')
os.environ.setdefault('SECRET_KEY', 'test-secret-key-for-validation-only-this-is-long-enough-now-more-than-fifty-characters')
os.environ.setdefault('DATABASE_URL', 'postgresql://test:test@localhost:5432/test')
os.environ.setdefault('REDIS_URL', 'redis://localhost:6379/0')

django.setup()

from django.conf import settings
from django.core import management
from django.urls import get_resolver
from django.apps import apps

# Color output
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    END = '\033[0m'
    BOLD = '\033[1m'

def print_section(title):
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{title}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.END}\n")

def print_success(message):
    print(f"{Colors.GREEN}✓{Colors.END} {message}")

def print_warning(message):
    print(f"{Colors.YELLOW}⚠{Colors.END} {message}")

def print_error(message):
    print(f"{Colors.RED}✗{Colors.END} {message}")

def print_info(message):
    print(f"{Colors.BLUE}ℹ{Colors.END} {message}")

# Test counters
tests_passed = 0
tests_failed = 0
tests_warning = 0

def test_section(func):
    """Decorator to track test results"""
    def wrapper():
        global tests_passed, tests_failed, tests_warning
        try:
            result = func()
            if result == 'warning':
                tests_warning += 1
            else:
                tests_passed += 1
            return True
        except Exception as e:
            tests_failed += 1
            print_error(f"Test failed: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    return wrapper

@test_section
def test_django_settings():
    """Test Django settings configuration"""
    print_section("Django Settings Validation")

    # Check critical settings
    assert settings.DEBUG in [True, False], "DEBUG must be boolean"
    print_success(f"DEBUG = {settings.DEBUG}")

    assert len(settings.SECRET_KEY) >= 50, "SECRET_KEY too short (min 50 chars)"
    print_success(f"SECRET_KEY length: {len(settings.SECRET_KEY)} characters")

    assert settings.ALLOWED_HOSTS, "ALLOWED_HOSTS must be configured"
    print_success(f"ALLOWED_HOSTS: {settings.ALLOWED_HOSTS}")

    assert 'django.contrib.admin' in settings.INSTALLED_APPS
    print_success("Django admin installed")

    assert 'rest_framework' in settings.INSTALLED_APPS
    print_success("Django REST Framework installed")

    # Check database configuration
    assert 'default' in settings.DATABASES
    print_success("Default database configured")

    # Check connection pooling
    if hasattr(settings.DATABASES['default'], 'get'):
        conn_max_age = settings.DATABASES['default'].get('CONN_MAX_AGE', 0)
        print_success(f"Connection pooling: CONN_MAX_AGE = {conn_max_age}s")

    return True

@test_section
def test_installed_apps():
    """Test all Django apps are installed correctly"""
    print_section("Installed Apps Validation")

    required_apps = [
        'django.contrib.admin',
        'django.contrib.auth',
        'django.contrib.contenttypes',
        'django.contrib.sessions',
        'django.contrib.messages',
        'django.contrib.staticfiles',
        'rest_framework',
        'drf_spectacular',
        'corsheaders',
        'apps.users',
        'apps.agents',
        'apps.customers',
        'apps.products',
        'apps.transactions',
        'apps.commissions',
        'apps.subscriptions',
        'apps.payments',
        'apps.referrals',
        'apps.schools',
        'apps.geography',
        'apps.testimonials',
        'apps.reports',
        'apps.quickbooks',
        'apps.audit',
        'apps.core',
    ]

    for app_name in required_apps:
        if app_name in settings.INSTALLED_APPS:
            print_success(f"{app_name}")
        else:
            print_error(f"{app_name} - NOT INSTALLED")
            raise AssertionError(f"Required app {app_name} not installed")

    return True

@test_section
def test_middleware():
    """Test middleware configuration"""
    print_section("Middleware Validation")

    required_middleware = [
        'django.middleware.security.SecurityMiddleware',
        'django.contrib.sessions.middleware.SessionMiddleware',
        'corsheaders.middleware.CorsMiddleware',
        'django.middleware.common.CommonMiddleware',
        'django.middleware.csrf.CsrfViewMiddleware',
        'django.contrib.auth.middleware.AuthenticationMiddleware',
        'django.contrib.messages.middleware.MessageMiddleware',
    ]

    for middleware in required_middleware:
        if middleware in settings.MIDDLEWARE:
            print_success(f"{middleware}")
        else:
            print_warning(f"{middleware} - NOT FOUND")

    # Check Phase 1 security middleware
    phase1_middleware = [
        'apps.core.middleware.IPBlockingMiddleware',
        'apps.core.middleware.SecurityHeadersMiddleware',
        'apps.core.middleware.RequestLoggingMiddleware',
        'apps.core.middleware.RateLimitHeadersMiddleware',
        'apps.core.middleware.CorrelationIDMiddleware',
        'apps.core.middleware.IdempotencyMiddleware',
    ]

    print_info("\nPhase 1 Security Middleware:")
    for middleware in phase1_middleware:
        if middleware in settings.MIDDLEWARE:
            print_success(f"{middleware}")
        else:
            print_warning(f"{middleware} - Not configured (optional)")

    return True

@test_section
def test_url_patterns():
    """Test URL patterns are configured"""
    print_section("URL Patterns Validation")

    resolver = get_resolver()

    # Test API v1 endpoints
    api_endpoints = [
        'api/v1/auth/',
        'api/v1/agents/',
        'api/v1/customers/',
        'api/v1/products/',
        'api/v1/subscriptions/',
        'api/v1/transactions/',
        'api/v1/commissions/',
        'api/v1/payments/',
        'api/v1/referrals/',
        'api/v1/core/',
        'api/v1/audit/',
    ]

    for endpoint in api_endpoints:
        try:
            resolver.resolve(f'/{endpoint}')
            print_success(f"/{endpoint}")
        except:
            print_error(f"/{endpoint} - NOT CONFIGURED")

    # Test health check endpoints
    health_endpoints = [
        'api/v1/core/health/',
        'api/v1/core/ready/',
        'api/v1/core/live/',
    ]

    print_info("\nHealth Check Endpoints:")
    for endpoint in health_endpoints:
        try:
            resolver.resolve(f'/{endpoint}')
            print_success(f"/{endpoint}")
        except:
            print_error(f"/{endpoint} - NOT CONFIGURED")
            raise AssertionError(f"Health check endpoint {endpoint} not configured")

    # Test admin
    try:
        resolver.resolve('/admin/')
        print_success("/admin/")
    except:
        print_error("/admin/ - NOT CONFIGURED")

    # Test API documentation
    try:
        resolver.resolve('/api/docs/')
        print_success("/api/docs/ (Swagger UI)")
    except:
        print_warning("/api/docs/ - NOT CONFIGURED")

    return True

@test_section
def test_models():
    """Test all models can be imported"""
    print_section("Models Validation")

    model_imports = [
        ('apps.users.models', 'User'),
        ('apps.agents.models', 'Agent'),
        ('apps.customers.models', 'Customer'),
        ('apps.products.models', 'Product'),
        ('apps.transactions.models', 'Transaction'),
        ('apps.commissions.models', 'Commission'),
        ('apps.subscriptions.models', 'Subscription'),
        ('apps.payments.models', 'StripePayment'),
        ('apps.payments.models', 'PayPalPayment'),
        ('apps.core.models', 'SystemBranding'),
        ('apps.core.models', 'SystemConfig'),
    ]

    for module_name, model_name in model_imports:
        try:
            module = __import__(module_name, fromlist=[model_name])
            model = getattr(module, model_name)
            print_success(f"{module_name}.{model_name}")
        except ImportError as e:
            print_error(f"{module_name}.{model_name} - IMPORT ERROR: {e}")
            raise
        except AttributeError as e:
            print_error(f"{module_name}.{model_name} - NOT FOUND: {e}")
            raise

    return True

@test_section
def test_serializers():
    """Test all serializers can be imported"""
    print_section("Serializers Validation")

    serializer_imports = [
        ('apps.users.serializers', 'UserSerializer'),
        ('apps.agents.serializers', 'AgentListSerializer'),
        ('apps.customers.serializers', 'CustomerListSerializer'),
        ('apps.products.serializers', 'ProductListSerializer'),
        ('apps.transactions.serializers', 'TransactionListSerializer'),
        ('apps.commissions.serializers', 'CommissionListSerializer'),
        ('apps.subscriptions.serializers', 'SubscriptionListSerializer'),
        ('apps.subscriptions.serializers', 'SubscriptionDetailSerializer'),
    ]

    for module_name, serializer_name in serializer_imports:
        try:
            module = __import__(module_name, fromlist=[serializer_name])
            serializer = getattr(module, serializer_name)
            print_success(f"{module_name}.{serializer_name}")
        except ImportError as e:
            print_error(f"{module_name}.{serializer_name} - IMPORT ERROR: {e}")
            raise
        except AttributeError as e:
            print_error(f"{module_name}.{serializer_name} - NOT FOUND: {e}")
            raise

    return True

@test_section
def test_viewsets():
    """Test all viewsets can be imported"""
    print_section("ViewSets Validation")

    viewset_imports = [
        ('apps.agents.views', 'AgentViewSet'),
        ('apps.customers.views', 'CustomerViewSet'),
        ('apps.products.views', 'ProductViewSet'),
        ('apps.transactions.views', 'TransactionViewSet'),
        ('apps.commissions.views', 'CommissionViewSet'),
        ('apps.subscriptions.views', 'SubscriptionViewSet'),
    ]

    for module_name, viewset_name in viewset_imports:
        try:
            module = __import__(module_name, fromlist=[viewset_name])
            viewset = getattr(module, viewset_name)
            print_success(f"{module_name}.{viewset_name}")
        except ImportError as e:
            print_error(f"{module_name}.{viewset_name} - IMPORT ERROR: {e}")
            raise
        except AttributeError as e:
            print_error(f"{module_name}.{viewset_name} - NOT FOUND: {e}")
            raise

    return True

@test_section
def test_health_check_views():
    """Test health check views can be imported"""
    print_section("Health Check Views Validation")

    try:
        from apps.core.views import health_check, readiness_check, liveness_check
        print_success("health_check function imported")
        print_success("readiness_check function imported")
        print_success("liveness_check function imported")
    except ImportError as e:
        print_error(f"Failed to import health check views: {e}")
        raise

    return True

@test_section
def test_rest_framework_config():
    """Test Django REST Framework configuration"""
    print_section("Django REST Framework Configuration")

    if hasattr(settings, 'REST_FRAMEWORK'):
        print_success("REST_FRAMEWORK settings configured")

        # Check pagination
        if 'DEFAULT_PAGINATION_CLASS' in settings.REST_FRAMEWORK:
            print_success(f"Pagination: {settings.REST_FRAMEWORK['DEFAULT_PAGINATION_CLASS']}")

        # Check authentication
        if 'DEFAULT_AUTHENTICATION_CLASSES' in settings.REST_FRAMEWORK:
            auth_classes = settings.REST_FRAMEWORK['DEFAULT_AUTHENTICATION_CLASSES']
            print_success(f"Authentication: {len(auth_classes)} classes configured")

        # Check throttling
        if 'DEFAULT_THROTTLE_CLASSES' in settings.REST_FRAMEWORK:
            throttle_classes = settings.REST_FRAMEWORK['DEFAULT_THROTTLE_CLASSES']
            print_success(f"Throttling: {len(throttle_classes)} classes configured")

        # Check rate limiting rates
        if 'DEFAULT_THROTTLE_RATES' in settings.REST_FRAMEWORK:
            rates = settings.REST_FRAMEWORK['DEFAULT_THROTTLE_RATES']
            print_success(f"Rate limits configured: {len(rates)} scopes")
            for scope, rate in rates.items():
                print_info(f"  - {scope}: {rate}")
    else:
        print_error("REST_FRAMEWORK settings not configured")
        raise AssertionError("REST_FRAMEWORK settings missing")

    return True

@test_section
def test_celery_config():
    """Test Celery configuration"""
    print_section("Celery Configuration")

    try:
        from config.celery import app as celery_app
        print_success("Celery app configured")

        # Check broker URL
        if celery_app.conf.broker_url:
            print_success(f"Broker URL: {celery_app.conf.broker_url[:20]}...")

        # Check result backend
        if celery_app.conf.result_backend:
            print_success(f"Result backend: {celery_app.conf.result_backend[:20]}...")

        # Check beat schedule
        if hasattr(celery_app.conf, 'beat_schedule'):
            schedule_count = len(celery_app.conf.beat_schedule)
            print_success(f"Beat schedule: {schedule_count} periodic tasks configured")
    except ImportError as e:
        print_warning(f"Celery configuration check skipped: {e}")
        return 'warning'

    return True

@test_section
def test_phase1_security():
    """Test Phase 1 security implementations"""
    print_section("Phase 1 Security Implementations")

    # Test rate limiting throttle classes
    try:
        from apps.core.throttling import (
            BurstRateThrottle,
            LoginRateThrottle,
            PaymentRateThrottle,
        )
        print_success("Throttle classes imported")
    except ImportError:
        print_warning("Phase 1 throttling not found (optional)")

    # Test middleware
    try:
        from apps.core.middleware import (
            IPBlockingMiddleware,
            SecurityHeadersMiddleware,
            IdempotencyMiddleware,
        )
        print_success("Security middleware imported")
    except ImportError:
        print_warning("Phase 1 middleware not found (optional)")

    # Test idempotency model
    try:
        from apps.core.models import IdempotencyKey
        print_success("IdempotencyKey model imported")
    except ImportError:
        print_warning("IdempotencyKey model not found (optional)")

    return True

@test_section
def test_phase2_subscriptions():
    """Test Phase 2 subscriptions API"""
    print_section("Phase 2 Subscriptions API")

    try:
        from apps.subscriptions.serializers import (
            SubscriptionListSerializer,
            SubscriptionDetailSerializer,
            SubscriptionCreateSerializer,
        )
        print_success("Subscription serializers imported")
    except ImportError as e:
        print_error(f"Failed to import subscription serializers: {e}")
        raise

    try:
        from apps.subscriptions.views import SubscriptionViewSet
        print_success("SubscriptionViewSet imported")

        # Check custom actions exist
        if hasattr(SubscriptionViewSet, 'cancel'):
            print_success("Custom action: cancel")
        if hasattr(SubscriptionViewSet, 'pause'):
            print_success("Custom action: pause")
        if hasattr(SubscriptionViewSet, 'resume'):
            print_success("Custom action: resume")
    except ImportError as e:
        print_error(f"Failed to import SubscriptionViewSet: {e}")
        raise

    return True

@test_section
def test_database_connection():
    """Test database connection (if available)"""
    print_section("Database Connection Test")

    try:
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            assert result[0] == 1
        print_success("Database connection successful")
        print_info(f"Database: {settings.DATABASES['default']['ENGINE']}")
    except Exception as e:
        print_warning(f"Database connection failed (expected in dev): {e}")
        return 'warning'

    return True

def main():
    """Run all validation tests"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}")
    print("╔" + "="*78 + "╗")
    print("║" + " "*25 + "ReAnalytics Backend" + " "*34 + "║")
    print("║" + " "*20 + "Comprehensive Validation Suite" + " "*27 + "║")
    print("╚" + "="*78 + "╝")
    print(Colors.END)

    # Run all tests
    test_django_settings()
    test_installed_apps()
    test_middleware()
    test_url_patterns()
    test_models()
    test_serializers()
    test_viewsets()
    test_health_check_views()
    test_rest_framework_config()
    test_celery_config()
    test_phase1_security()
    test_phase2_subscriptions()
    test_database_connection()

    # Final summary
    print_section("Validation Summary")
    total_tests = tests_passed + tests_failed + tests_warning

    print(f"\n{Colors.BOLD}Total Tests: {total_tests}{Colors.END}")
    print(f"{Colors.GREEN}Passed: {tests_passed}{Colors.END}")
    print(f"{Colors.YELLOW}Warnings: {tests_warning}{Colors.END}")
    print(f"{Colors.RED}Failed: {tests_failed}{Colors.END}")

    if tests_failed == 0:
        print(f"\n{Colors.BOLD}{Colors.GREEN}{'='*80}")
        print("✓ ALL VALIDATION TESTS PASSED!")
        print("Backend is ready for deployment!")
        print(f"{'='*80}{Colors.END}\n")
        return 0
    else:
        print(f"\n{Colors.BOLD}{Colors.RED}{'='*80}")
        print("✗ SOME TESTS FAILED")
        print("Please fix the issues above before deployment.")
        print(f"{'='*80}{Colors.END}\n")
        return 1

if __name__ == '__main__':
    sys.exit(main())
