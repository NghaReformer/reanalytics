"""
Middleware for automatic audit logging of requests.

This middleware automatically logs sensitive requests without requiring
explicit audit log calls in views.
"""
import time
from django.conf import settings
from django.utils.deprecation import MiddlewareMixin

from apps.audit.services import AuditLogger
from apps.audit.utils import should_log_request, get_client_ip


class AuditMiddleware(MiddlewareMixin):
    """
    Middleware to automatically log certain requests.

    This middleware intercepts requests and responses to automatically
    create audit logs for sensitive operations.
    """

    def process_request(self, request):
        """
        Process incoming request.

        Store request start time for performance tracking.
        """
        request._audit_start_time = time.time()
        return None

    def process_response(self, request, response):
        """
        Process response and create audit log if needed.

        Args:
            request: Django HttpRequest object
            response: Django HttpResponse object

        Returns:
            HttpResponse: Unmodified response
        """
        # Skip if audit logging is disabled
        if not getattr(settings, 'AUDIT_ENABLED', True):
            return response

        # Skip if request shouldn't be logged
        if not should_log_request(request):
            return response

        # Skip successful GET requests
        if request.method == 'GET' and 200 <= response.status_code < 300:
            return response

        # Determine action based on request
        action = self._determine_action(request, response)

        # Determine if successful
        success = 200 <= response.status_code < 400

        # Calculate request duration
        duration = None
        if hasattr(request, '_audit_start_time'):
            duration = time.time() - request._audit_start_time

        # Extract metadata
        metadata = {
            'status_code': response.status_code,
            'content_type': response.get('Content-Type', ''),
        }

        if duration:
            metadata['duration_ms'] = round(duration * 1000, 2)

        # Get user if authenticated
        user = request.user if hasattr(request, 'user') and request.user.is_authenticated else None

        # Create audit log
        try:
            AuditLogger.log(
                action=action,
                user=user,
                request=request,
                success=success,
                metadata=metadata,
                severity=self._determine_severity(response.status_code),
            )
        except Exception:
            # Fail silently - don't break the application
            pass

        return response

    def process_exception(self, request, exception):
        """
        Log exceptions as audit events.

        Args:
            request: Django HttpRequest object
            exception: Exception that was raised

        Returns:
            None: Let Django handle the exception
        """
        # Skip if audit logging is disabled
        if not getattr(settings, 'AUDIT_ENABLED', True):
            return None

        # Get user if authenticated
        user = request.user if hasattr(request, 'user') and request.user.is_authenticated else None

        # Create audit log for exception
        try:
            AuditLogger.log(
                action='system.error',
                user=user,
                request=request,
                success=False,
                error_message=str(exception)[:1000],
                metadata={
                    'exception_type': exception.__class__.__name__,
                    'exception_message': str(exception),
                },
                severity='error',
            )
        except Exception:
            # Fail silently
            pass

        return None

    def _determine_action(self, request, response):
        """
        Determine action type from request and response.

        Args:
            request: Django HttpRequest object
            response: Django HttpResponse object

        Returns:
            str: Action type for audit log
        """
        path = request.path.lower()

        # Login/logout
        if 'login' in path:
            if 200 <= response.status_code < 300:
                return 'user.login'
            else:
                return 'user.login_failed'
        elif 'logout' in path:
            return 'user.logout'

        # Password operations
        elif 'password' in path:
            if 'reset' in path:
                return 'user.password_reset_requested'
            else:
                return 'user.password_changed'

        # Transactions
        elif '/transactions/' in path:
            if request.method == 'POST':
                return 'transaction.created'
            elif request.method in ['PUT', 'PATCH']:
                return 'transaction.updated'
            elif request.method == 'DELETE':
                return 'transaction.deleted'

        # Commissions
        elif '/commissions/' in path:
            if 'approve' in path:
                return 'commission.approved'
            elif 'reject' in path:
                return 'commission.rejected'
            elif 'pay' in path:
                return 'commission.paid'
            elif request.method == 'POST':
                return 'commission.created'

        # Payments
        elif '/payments/' in path or '/payouts/' in path:
            if request.method == 'POST':
                return 'payment.processed'

        # Agents
        elif '/agents/' in path:
            if 'approve' in path:
                return 'agent.approved'
            elif 'reject' in path:
                return 'agent.rejected'
            elif 'suspend' in path:
                return 'agent.suspended'
            elif request.method == 'POST':
                return 'agent.created'

        # Export actions
        elif 'export' in path:
            return 'admin.data_export'

        # Bulk actions
        elif 'bulk' in path:
            return 'admin.bulk_action'

        # Security events
        elif response.status_code == 401:
            return 'security.unauthorized_access'
        elif response.status_code == 403:
            return 'security.permission_denied'

        # Default action based on method
        method_actions = {
            'POST': 'admin.created',
            'PUT': 'admin.updated',
            'PATCH': 'admin.updated',
            'DELETE': 'admin.deleted',
        }
        return method_actions.get(request.method, 'system.request')

    def _determine_severity(self, status_code):
        """
        Determine severity based on status code.

        Args:
            status_code: HTTP status code

        Returns:
            str: Severity level
        """
        if status_code >= 500:
            return 'error'
        elif status_code >= 400:
            return 'warning'
        else:
            return 'info'


class SecurityAuditMiddleware(MiddlewareMixin):
    """
    Middleware specifically for security event tracking.

    This middleware tracks security-related events such as:
    - Failed authentication attempts
    - Rate limiting violations
    - Suspicious access patterns
    """

    def process_request(self, request):
        """
        Check for security issues in incoming request.
        """
        # Skip if audit logging is disabled
        if not getattr(settings, 'AUDIT_ENABLED', True):
            return None

        # Check for rate limiting headers (if using a rate limiter)
        if hasattr(request, 'limited') and request.limited:
            user = request.user if hasattr(request, 'user') and request.user.is_authenticated else None

            AuditLogger.log_security_event(
                event_type='security.rate_limit_exceeded',
                severity='warning',
                user=user,
                request=request,
                details={
                    'path': request.path,
                    'method': request.method,
                }
            )

        return None

    def process_response(self, request, response):
        """
        Check response for security events.
        """
        # Skip if audit logging is disabled
        if not getattr(settings, 'AUDIT_ENABLED', True):
            return response

        # Log failed authentication attempts
        if response.status_code == 401:
            AuditLogger.log_security_event(
                event_type='security.unauthorized_access',
                severity='warning',
                user=getattr(request, 'user', None) if hasattr(request, 'user') else None,
                request=request,
                details={
                    'path': request.path,
                    'attempted_action': request.method,
                }
            )

        # Log permission denied
        elif response.status_code == 403:
            user = request.user if hasattr(request, 'user') and request.user.is_authenticated else None

            AuditLogger.log_security_event(
                event_type='security.permission_denied',
                severity='warning',
                user=user,
                request=request,
                details={
                    'path': request.path,
                    'attempted_action': request.method,
                }
            )

        return response
