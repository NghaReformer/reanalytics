"""
Custom middleware for security and performance.

Implements:
- IP blocking based on failed login attempts
- Request logging with security event tracking
- Performance monitoring headers
"""

import logging
import time
from django.http import JsonResponse
from django.utils.deprecation import MiddlewareMixin
from django.core.cache import cache

from .throttling import check_ip_blocked, get_client_ip

logger = logging.getLogger(__name__)


class IPBlockingMiddleware(MiddlewareMixin):
    """
    Block requests from IP addresses that have exceeded login attempt limits.

    IPs are automatically blocked after 10 failed login attempts within 1 hour.
    Blocked IPs remain blocked for 24 hours unless manually unblocked.

    SECURITY: This middleware runs early in the request cycle to block
    malicious IPs before they consume resources.
    """

    def process_request(self, request):
        """
        Check if the requesting IP is blocked.

        Returns:
            JsonResponse with 403 status if IP is blocked, None otherwise
        """
        # Skip health check endpoint, API docs, and admin
        exempt_paths = [
            '/api/v1/health/',
            '/api/v1/core/health/',
            '/api/v1/core/live/',
            '/api/v1/core/ready/',
            '/api/docs/',
            '/api/redoc/',
            '/api/schema/',
            '/admin/',
        ]
        if any(request.path.startswith(path) for path in exempt_paths):
            return None

        # Check if IP is blocked
        if check_ip_blocked(request):
            ip = get_client_ip(request)

            logger.warning(
                f"Blocked request from IP {ip} to {request.path}",
                extra={
                    'ip_address': ip,
                    'path': request.path,
                    'method': request.method,
                    'security_event': True,
                    'action': 'request_blocked'
                }
            )

            return JsonResponse(
                {
                    'error': 'Access denied',
                    'detail': 'Your IP address has been temporarily blocked due to suspicious activity. '
                              'Please contact support if you believe this is an error.',
                    'code': 'ip_blocked'
                },
                status=403
            )

        return None


class SecurityHeadersMiddleware(MiddlewareMixin):
    """
    Add security-related headers to all responses.

    Headers added:
    - X-Content-Type-Options: nosniff
    - X-Frame-Options: DENY
    - X-XSS-Protection: 1; mode=block
    - Referrer-Policy: strict-origin-when-cross-origin
    """

    def process_response(self, request, response):
        """Add security headers to response"""
        # Prevent MIME type sniffing
        response['X-Content-Type-Options'] = 'nosniff'

        # Prevent clickjacking (if not already set by Django)
        if 'X-Frame-Options' not in response:
            response['X-Frame-Options'] = 'DENY'

        # Enable XSS protection (legacy browsers)
        response['X-XSS-Protection'] = '1; mode=block'

        # Referrer policy
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'

        # Content Security Policy for API responses
        # Allow resources for API documentation
        if request.path in ['/api/docs/', '/api/redoc/', '/api/schema/']:
            response['Content-Security-Policy'] = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: https:; "
                "font-src 'self' data:; "
                "connect-src 'self' http://localhost:* http://127.0.0.1:*"
            )
        elif request.path.startswith('/api/'):
            response['Content-Security-Policy'] = "default-src 'none'"

        return response


class RequestLoggingMiddleware(MiddlewareMixin):
    """
    Log all requests with timing information.

    Logs include:
    - Request method and path
    - User ID (if authenticated)
    - IP address
    - Response status code
    - Processing time
    - Security-relevant events
    """

    def process_request(self, request):
        """Store request start time"""
        request._start_time = time.time()
        return None

    def process_response(self, request, response):
        """Log request details after processing"""
        # Skip health check endpoint to reduce log noise
        if request.path == '/api/v1/health/':
            return response

        # Calculate request duration
        duration = None
        if hasattr(request, '_start_time'):
            duration = time.time() - request._start_time

        # Get user info
        user_id = None
        if hasattr(request, 'user') and request.user.is_authenticated:
            user_id = request.user.pk

        # Get IP address
        ip = get_client_ip(request)

        # Determine log level based on status code
        status_code = response.status_code
        if status_code >= 500:
            log_level = logging.ERROR
        elif status_code >= 400:
            log_level = logging.WARNING
        else:
            log_level = logging.INFO

        # Log request
        logger.log(
            log_level,
            f"{request.method} {request.path} - {status_code}",
            extra={
                'method': request.method,
                'path': request.path,
                'status_code': status_code,
                'duration_ms': round(duration * 1000, 2) if duration else None,
                'user_id': user_id,
                'ip_address': ip,
                'user_agent': request.META.get('HTTP_USER_AGENT', ''),
                'request_id': getattr(request, 'id', None),
            }
        )

        # Add processing time header for debugging
        if duration:
            response['X-Processing-Time'] = f"{duration:.3f}s"

        return response


class RateLimitHeadersMiddleware(MiddlewareMixin):
    """
    Add rate limit information to response headers.

    Provides transparency about rate limits:
    - X-RateLimit-Limit: Maximum requests allowed
    - X-RateLimit-Remaining: Requests remaining in current window
    - X-RateLimit-Reset: Time when the rate limit resets (Unix timestamp)
    """

    def process_response(self, request, response):
        """Add rate limit headers if throttling info is available"""
        # This middleware works with DRF's throttling system
        # The throttle instance stores information in the request

        if hasattr(request, 'throttle_duration'):
            # Request was throttled
            response['Retry-After'] = str(int(request.throttle_duration))

        # Add general rate limit info (from throttle classes)
        if hasattr(request, 'successful_throttle'):
            # Get throttle info from the request
            # This is a simplified version - extend based on your needs
            response['X-RateLimit-Limit'] = '1000'  # Default user limit per hour
            # Remaining requests would require querying the cache
            # Implementation depends on your throttle backend

        return response


class CorrelationIDMiddleware(MiddlewareMixin):
    """
    Add a unique correlation ID to each request for tracing.

    The correlation ID is:
    - Generated for each request
    - Added to the request object as 'request.id'
    - Returned in the X-Correlation-ID response header
    - Included in all log entries

    Useful for:
    - Tracing requests across multiple services
    - Correlating logs from different components
    - Debugging distributed systems
    """

    def process_request(self, request):
        """Generate or extract correlation ID"""
        import uuid

        # Try to get existing correlation ID from header
        correlation_id = request.META.get('HTTP_X_CORRELATION_ID')

        # Generate new ID if not provided
        if not correlation_id:
            correlation_id = str(uuid.uuid4())

        # Store on request for use in views and logging
        request.id = correlation_id
        request.correlation_id = correlation_id

        return None

    def process_response(self, request, response):
        """Add correlation ID to response"""
        if hasattr(request, 'correlation_id'):
            response['X-Correlation-ID'] = request.correlation_id

        return response


class MaintenanceModeMiddleware(MiddlewareMixin):
    """
    Enable maintenance mode to block all requests during deployments.

    Maintenance mode can be enabled via cache:
        from django.core.cache import cache
        cache.set('maintenance_mode', True, 3600)  # Enable for 1 hour

    To disable:
        cache.delete('maintenance_mode')

    Excludes:
    - Health check endpoint
    - Admin endpoints (for staff)
    - Static/media files
    """

    def process_request(self, request):
        """Check if maintenance mode is enabled"""
        # Check if maintenance mode is active
        maintenance_mode = cache.get('maintenance_mode', False)

        if not maintenance_mode:
            return None

        # Allow certain paths during maintenance
        allowed_paths = [
            '/api/v1/health/',
            '/admin/',
            '/static/',
            '/media/',
        ]

        # Check if path is allowed
        if any(request.path.startswith(path) for path in allowed_paths):
            return None

        # Allow staff users
        if hasattr(request, 'user') and request.user.is_authenticated and request.user.is_staff:
            return None

        # Return maintenance mode response
        logger.info(
            f"Maintenance mode: Blocked request to {request.path}",
            extra={
                'path': request.path,
                'ip_address': get_client_ip(request),
                'maintenance_mode': True
            }
        )

        return JsonResponse(
            {
                'error': 'Service unavailable',
                'detail': 'The system is currently undergoing maintenance. Please try again later.',
                'code': 'maintenance_mode',
                'maintenance': True
            },
            status=503
        )


def enable_maintenance_mode(duration_seconds=3600):
    """
    Enable maintenance mode.

    Args:
        duration_seconds: How long to enable maintenance mode (default: 1 hour)

    Usage:
        from apps.core.middleware import enable_maintenance_mode
        enable_maintenance_mode(1800)  # Enable for 30 minutes
    """
    cache.set('maintenance_mode', True, duration_seconds)
    logger.warning(
        f"Maintenance mode enabled for {duration_seconds} seconds",
        extra={'maintenance_mode': True, 'duration': duration_seconds}
    )


def disable_maintenance_mode():
    """
    Disable maintenance mode.

    Usage:
        from apps.core.middleware import disable_maintenance_mode
        disable_maintenance_mode()
    """
    cache.delete('maintenance_mode')
    logger.info("Maintenance mode disabled", extra={'maintenance_mode': False})


class IdempotencyMiddleware(MiddlewareMixin):
    """
    Middleware to handle idempotency keys for critical operations.

    Prevents duplicate execution of POST, PUT, PATCH, DELETE requests by:
    1. Checking for 'Idempotency-Key' header in the request
    2. Looking up existing cached responses for that key
    3. Returning cached response if found (with X-Idempotent-Replay header)
    4. Storing successful responses (2xx) for future replay

    Only applies to specific critical paths:
    - /api/v1/payments/*
    - /api/v1/transactions/*
    - /api/v1/commissions/*

    Security features:
    - Request body is hashed to detect replay attacks with modified payloads
    - Keys expire after 24 hours
    - Only successful responses (2xx) are cached
    - User and IP address are tracked for audit purposes

    Usage:
        Client sends header: Idempotency-Key: <unique-key>
        On replay: Response includes header: X-Idempotent-Replay: true
    """

    IDEMPOTENT_METHODS = ['POST', 'PUT', 'PATCH', 'DELETE']

    IDEMPOTENT_PATHS = [
        '/api/v1/payments/',
        '/api/v1/transactions/',
        '/api/v1/commissions/',
        '/api/v1/subscriptions/renew/',
        '/api/v1/webhooks/',
    ]

    def __init__(self, get_response):
        self.get_response = get_response
        super().__init__(get_response)

    def __call__(self, request):
        # Only process idempotent methods
        if request.method not in self.IDEMPOTENT_METHODS:
            return self.get_response(request)

        # Only process specific paths
        if not any(request.path.startswith(path) for path in self.IDEMPOTENT_PATHS):
            return self.get_response(request)

        # Check for idempotency key
        idempotency_key = request.headers.get('Idempotency-Key')
        if not idempotency_key:
            # No idempotency key provided, process normally
            return self.get_response(request)

        # Validate key format
        if len(idempotency_key) > 255:
            logger.warning(
                f"Idempotency key too long: {len(idempotency_key)} characters",
                extra={
                    'ip_address': get_client_ip(request),
                    'path': request.path,
                    'key_length': len(idempotency_key)
                }
            )
            return JsonResponse(
                {
                    'error': 'Invalid idempotency key',
                    'detail': 'Idempotency key must be 255 characters or less',
                    'code': 'invalid_idempotency_key'
                },
                status=400
            )

        # Check if key exists and is not expired
        from apps.core.models import IdempotencyKey

        existing = IdempotencyKey.get_valid_key(idempotency_key)

        if existing:
            # Verify request body hash matches (prevent replay with different payload)
            current_hash = self._hash_body(request.body)
            if existing.request_body_hash != current_hash:
                logger.warning(
                    f"Idempotency key replay with different payload: {idempotency_key}",
                    extra={
                        'ip_address': get_client_ip(request),
                        'path': request.path,
                        'user': request.user.email if request.user.is_authenticated else None,
                        'security_event': True,
                        'action': 'idempotency_payload_mismatch'
                    }
                )
                return JsonResponse(
                    {
                        'error': 'Idempotency key conflict',
                        'detail': 'This idempotency key was already used with a different request payload',
                        'code': 'idempotency_key_conflict'
                    },
                    status=409
                )

            # Return cached response
            logger.info(
                f"Returning cached response for idempotency key: {idempotency_key}",
                extra={
                    'ip_address': get_client_ip(request),
                    'path': request.path,
                    'user': request.user.email if request.user.is_authenticated else None,
                    'idempotency_key': idempotency_key,
                    'cached_status': existing.response_status
                }
            )

            response = JsonResponse(
                existing.response_body,
                status=existing.response_status,
                safe=False  # Allow non-dict responses
            )

            # Add original response headers (excluding problematic ones)
            excluded_headers = {'content-length', 'transfer-encoding', 'content-encoding'}
            for header, value in existing.response_headers.items():
                if header.lower() not in excluded_headers:
                    response[header] = value

            # Add replay indicator
            response['X-Idempotent-Replay'] = 'true'

            return response

        # Process request
        response = self.get_response(request)

        # Store response if successful (2xx status)
        if 200 <= response.status_code < 300:
            try:
                # Parse response body
                response_body = {}
                if response.content:
                    import json
                    try:
                        response_body = json.loads(response.content)
                    except json.JSONDecodeError:
                        # If not JSON, store as string
                        response_body = {'content': response.content.decode('utf-8', errors='ignore')}

                # Extract response headers (excluding problematic ones)
                response_headers = {}
                excluded_headers = {
                    'content-length', 'transfer-encoding', 'content-encoding',
                    'set-cookie', 'cookie'
                }
                for header, value in response.items():
                    if header.lower() not in excluded_headers:
                        response_headers[header] = value

                # Create idempotency key record
                IdempotencyKey.objects.create(
                    key=idempotency_key,
                    request_path=request.path,
                    request_method=request.method,
                    request_body_hash=self._hash_body(request.body),
                    response_status=response.status_code,
                    response_body=response_body,
                    response_headers=response_headers,
                    user=request.user if request.user.is_authenticated else None,
                    ip_address=get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')[:500]
                )

                logger.info(
                    f"Stored idempotency key: {idempotency_key}",
                    extra={
                        'ip_address': get_client_ip(request),
                        'path': request.path,
                        'user': request.user.email if request.user.is_authenticated else None,
                        'idempotency_key': idempotency_key,
                        'status': response.status_code
                    }
                )

            except Exception as e:
                # Log error but don't fail the request
                logger.error(
                    f"Error storing idempotency key {idempotency_key}: {e}",
                    extra={
                        'ip_address': get_client_ip(request),
                        'path': request.path,
                        'error': str(e)
                    },
                    exc_info=True
                )

        return response

    def _hash_body(self, body):
        """
        Generate SHA256 hash of request body.

        Args:
            body (bytes): Request body

        Returns:
            str: Hexadecimal hash string
        """
        import hashlib
        if isinstance(body, str):
            body = body.encode('utf-8')
        return hashlib.sha256(body).hexdigest()
