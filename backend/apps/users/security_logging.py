"""
Security Logging Utilities
SECURITY: Logs security-related events for audit trail and monitoring
"""

import logging
from django.utils import timezone
from django.contrib.auth import get_user_model

# Get logger for security events
security_logger = logging.getLogger('security')

User = get_user_model()


class SecurityEventLogger:
    """Logger for security-related events"""

    # Event types
    EVENT_LOGIN_SUCCESS = 'login_success'
    EVENT_LOGIN_FAILURE = 'login_failure'
    EVENT_LOGOUT = 'logout'
    EVENT_PASSWORD_CHANGE = 'password_change'
    EVENT_PASSWORD_RESET_REQUEST = 'password_reset_request'
    EVENT_PASSWORD_RESET_COMPLETE = 'password_reset_complete'
    EVENT_EMAIL_VERIFICATION = 'email_verification'
    EVENT_ACCOUNT_LOCKED = 'account_locked'
    EVENT_ACCOUNT_UNLOCKED = 'account_unlocked'
    EVENT_PERMISSION_DENIED = 'permission_denied'
    EVENT_SUSPICIOUS_ACTIVITY = 'suspicious_activity'
    EVENT_DATA_EXPORT = 'data_export'
    EVENT_PRIVILEGE_ESCALATION = 'privilege_escalation'

    @classmethod
    def log_event(cls, event_type, user=None, ip_address=None, user_agent=None, details=None, request=None):
        """
        Log a security event

        Args:
            event_type: Type of security event
            user: User object or user ID
            ip_address: IP address of the request
            user_agent: User agent string
            details: Additional details about the event
            request: Django request object (will extract IP and user agent)
        """
        # Extract info from request if provided
        if request:
            if not ip_address:
                ip_address = cls._get_client_ip(request)
            if not user_agent:
                user_agent = request.META.get('HTTP_USER_AGENT', '')
            if not user:
                user = request.user if hasattr(request, 'user') and request.user.is_authenticated else None

        # Get user identifier
        user_id = None
        username = 'anonymous'
        if user:
            if isinstance(user, (str, int)):
                user_id = user
            else:
                user_id = user.pk
                username = user.email if hasattr(user, 'email') else str(user)

        # Log the event
        log_message = (
            f"[{event_type.upper()}] "
            f"User: {username} (ID: {user_id}) | "
            f"IP: {ip_address} | "
            f"Time: {timezone.now().isoformat()}"
        )

        if details:
            log_message += f" | Details: {details}"

        # Log at appropriate level
        if event_type in [cls.EVENT_LOGIN_FAILURE, cls.EVENT_PERMISSION_DENIED,
                         cls.EVENT_SUSPICIOUS_ACTIVITY, cls.EVENT_ACCOUNT_LOCKED]:
            security_logger.warning(log_message)
        elif event_type in [cls.EVENT_PRIVILEGE_ESCALATION]:
            security_logger.error(log_message)
        else:
            security_logger.info(log_message)

        # Store in database if needed (optional - create SecurityLog model)
        # SecurityLog.objects.create(
        #     event_type=event_type,
        #     user_id=user_id,
        #     ip_address=ip_address,
        #     user_agent=user_agent,
        #     details=details
        # )

    @staticmethod
    def _get_client_ip(request):
        """Extract client IP address from request"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip

    # Convenience methods for common events

    @classmethod
    def log_login_success(cls, user, request=None):
        """Log successful login"""
        cls.log_event(cls.EVENT_LOGIN_SUCCESS, user=user, request=request)

    @classmethod
    def log_login_failure(cls, username, ip_address, reason='Invalid credentials'):
        """Log failed login attempt"""
        cls.log_event(
            cls.EVENT_LOGIN_FAILURE,
            ip_address=ip_address,
            details=f"Username: {username}, Reason: {reason}"
        )

    @classmethod
    def log_password_change(cls, user, request=None):
        """Log password change"""
        cls.log_event(cls.EVENT_PASSWORD_CHANGE, user=user, request=request)

    @classmethod
    def log_permission_denied(cls, user, resource, action, request=None):
        """Log permission denied"""
        cls.log_event(
            cls.EVENT_PERMISSION_DENIED,
            user=user,
            request=request,
            details=f"Resource: {resource}, Action: {action}"
        )

    @classmethod
    def log_suspicious_activity(cls, user, activity_description, request=None):
        """Log suspicious activity"""
        cls.log_event(
            cls.EVENT_SUSPICIOUS_ACTIVITY,
            user=user,
            request=request,
            details=activity_description
        )


# Helper function to add to views
def log_security_event(event_type, **kwargs):
    """Convenience function to log security events"""
    SecurityEventLogger.log_event(event_type, **kwargs)
