"""
Custom throttle classes for rate limiting API requests.

Implements multiple layers of rate limiting to prevent abuse:
- Anonymous users: 100 requests/hour
- Authenticated users: 1000 requests/hour
- Burst protection: 60 requests/minute
- Login attempts: 5 requests/minute
- Payment operations: 30 requests/minute
- Registration: 5 requests/minute

SECURITY: All throttle violations are logged for monitoring and potential IP blocking.
"""

import logging
from rest_framework.throttling import (
    AnonRateThrottle,
    UserRateThrottle,
    SimpleRateThrottle
)
from django.core.cache import cache
from django.conf import settings

logger = logging.getLogger(__name__)


class BurstRateThrottle(UserRateThrottle):
    """
    Burst protection throttle - prevents rapid-fire requests.

    Rate: 60 requests per minute for authenticated users.

    Use this to prevent automated scripts from overwhelming the API
    even if they're under the hourly limit.
    """
    scope = 'burst'
    rate = '60/min'

    def throttle_failure(self):
        """Log burst throttle violations"""
        logger.warning(
            f"Burst rate limit exceeded for user: {self.get_cache_key()}",
            extra={'throttle_type': 'burst'}
        )
        return super().throttle_failure()


class LoginRateThrottle(SimpleRateThrottle):
    """
    Login-specific throttle to prevent brute force attacks.

    Rate: 5 requests per minute per IP address.

    SECURITY: Critical for preventing credential stuffing attacks.
    Failed login attempts trigger additional monitoring.
    """
    scope = 'login'
    rate = '5/min'

    def get_cache_key(self, request, view):
        """Use IP address as the throttle key for login attempts"""
        if request.user and request.user.is_authenticated:
            # Also limit authenticated users (unusual, but prevents token abuse)
            ident = request.user.pk
        else:
            ident = self.get_ident(request)

        return self.cache_format % {
            'scope': self.scope,
            'ident': ident
        }

    def throttle_failure(self):
        """Log failed login throttle and track IP for potential blocking"""
        ip = self.get_ident(self.request) if hasattr(self, 'request') else 'unknown'
        logger.warning(
            f"Login rate limit exceeded from IP: {ip}",
            extra={
                'throttle_type': 'login',
                'ip_address': ip,
                'security_event': True
            }
        )

        # Track failed attempts for IP blocking
        self._track_failed_attempts(ip)
        return super().throttle_failure()

    def _track_failed_attempts(self, ip):
        """Track failed login attempts for IP blocking"""
        cache_key = f'login_failures:{ip}'
        failures = cache.get(cache_key, 0)
        failures += 1

        # Store for 1 hour
        cache.set(cache_key, failures, 3600)

        # If failures exceed threshold, mark IP for blocking
        if failures >= 10:
            block_key = f'blocked_ip:{ip}'
            cache.set(block_key, True, 86400)  # Block for 24 hours
            logger.critical(
                f"IP {ip} blocked due to {failures} failed login attempts",
                extra={
                    'ip_address': ip,
                    'failure_count': failures,
                    'security_event': True,
                    'action': 'ip_blocked'
                }
            )


class PaymentRateThrottle(UserRateThrottle):
    """
    Payment operation throttle.

    Rate: 30 requests per minute for payment-related endpoints.

    SECURITY: Prevents rapid payment attempts that could indicate fraud.
    Lower rate than general API to protect financial operations.
    """
    scope = 'payment'
    rate = '30/min'

    def throttle_failure(self):
        """Log payment throttle violations"""
        user_id = self.request.user.pk if hasattr(self, 'request') and self.request.user.is_authenticated else 'anonymous'
        logger.warning(
            f"Payment rate limit exceeded for user: {user_id}",
            extra={
                'throttle_type': 'payment',
                'user_id': user_id,
                'security_event': True
            }
        )
        return super().throttle_failure()


class RegistrationRateThrottle(AnonRateThrottle):
    """
    Registration throttle to prevent fake account creation.

    Rate: 5 requests per minute per IP address.

    SECURITY: Prevents bulk account creation for spam or abuse.
    Uses IP address as key since users aren't authenticated yet.
    """
    scope = 'registration'
    rate = '5/min'

    def throttle_failure(self):
        """Log registration throttle violations"""
        ip = self.get_ident(self.request) if hasattr(self, 'request') else 'unknown'
        logger.warning(
            f"Registration rate limit exceeded from IP: {ip}",
            extra={
                'throttle_type': 'registration',
                'ip_address': ip,
                'security_event': True
            }
        )
        return super().throttle_failure()


class WebhookRateThrottle(SimpleRateThrottle):
    """
    Webhook throttle to prevent webhook spam.

    Rate: 100 requests per minute.

    SECURITY: Prevents malicious actors from overwhelming webhook endpoints.
    Uses IP address for identification.
    """
    scope = 'webhook'
    rate = '100/min'

    def get_cache_key(self, request, view):
        """Use IP address for webhook throttling"""
        ident = self.get_ident(request)
        return self.cache_format % {
            'scope': self.scope,
            'ident': ident
        }

    def throttle_failure(self):
        """Log webhook throttle violations"""
        ip = self.get_ident(self.request) if hasattr(self, 'request') else 'unknown'
        logger.warning(
            f"Webhook rate limit exceeded from IP: {ip}",
            extra={
                'throttle_type': 'webhook',
                'ip_address': ip,
                'security_event': True
            }
        )
        return super().throttle_failure()


class AdminRateThrottle(UserRateThrottle):
    """
    Admin operation throttle - higher limits for admin users.

    Rate: 5000 requests per hour for admin operations.

    Allows admins to perform bulk operations while still
    preventing abuse of compromised admin accounts.
    """
    scope = 'admin'
    rate = '5000/hour'

    def allow_request(self, request, view):
        """Only apply to admin users"""
        if not request.user or not request.user.is_authenticated:
            return True  # Don't throttle unauthenticated requests here

        if not request.user.is_staff:
            return True  # Don't throttle non-admin users here

        return super().allow_request(request, view)


def check_ip_blocked(request):
    """
    Check if an IP address is blocked.

    Returns:
        bool: True if IP is blocked, False otherwise

    Used by middleware to block requests before they reach views.
    """
    ip = get_client_ip(request)
    block_key = f'blocked_ip:{ip}'
    is_blocked = cache.get(block_key, False)

    if is_blocked:
        logger.warning(
            f"Blocked IP {ip} attempted to access {request.path}",
            extra={
                'ip_address': ip,
                'path': request.path,
                'security_event': True,
                'action': 'blocked_request'
            }
        )

    return is_blocked


def get_client_ip(request):
    """
    Extract client IP address from request.

    Checks X-Forwarded-For header first (for proxied requests),
    then falls back to REMOTE_ADDR.

    Args:
        request: Django request object

    Returns:
        str: Client IP address
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        # X-Forwarded-For can contain multiple IPs, get the first one
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def unblock_ip(ip_address):
    """
    Manually unblock an IP address.

    Args:
        ip_address: IP address to unblock

    Returns:
        bool: True if IP was blocked and is now unblocked, False if wasn't blocked

    Usage:
        from apps.core.throttling import unblock_ip
        unblock_ip('192.168.1.100')
    """
    block_key = f'blocked_ip:{ip_address}'
    was_blocked = cache.get(block_key, False)

    if was_blocked:
        cache.delete(block_key)
        # Also clear login failures
        failures_key = f'login_failures:{ip_address}'
        cache.delete(failures_key)

        logger.info(
            f"IP {ip_address} manually unblocked",
            extra={
                'ip_address': ip_address,
                'security_event': True,
                'action': 'ip_unblocked'
            }
        )
        return True

    return False


def get_blocked_ips():
    """
    Get list of currently blocked IP addresses.

    Returns:
        list: List of blocked IP addresses

    Note: This requires scanning cache keys, which may be slow on large caches.
    For production use, consider maintaining a separate blocked IPs set.
    """
    # This is a simplified implementation
    # In production, maintain a dedicated cache/database of blocked IPs
    from django.core.cache import cache

    # Django's cache backend doesn't provide key scanning by default
    # This is a placeholder - implement based on your cache backend
    logger.warning(
        "get_blocked_ips() called but not fully implemented. "
        "Requires cache backend with key scanning support."
    )
    return []
