"""
Utility functions for audit logging.

Provides helper functions for IP extraction, data sanitization,
change computation, and other audit-related operations.
"""
from typing import Any, Dict, Optional, List
import json
from datetime import datetime, date
from decimal import Decimal
from django.core.serializers.json import DjangoJSONEncoder


def get_client_ip(request) -> Optional[str]:
    """
    Extract the real client IP address from request.

    Handles proxies, load balancers, and various header configurations.
    Prioritizes X-Forwarded-For and other proxy headers.

    Args:
        request: Django HttpRequest object

    Returns:
        str: Client IP address or None if not found
    """
    # List of headers to check in order of priority
    headers_to_check = [
        'HTTP_X_FORWARDED_FOR',
        'HTTP_X_REAL_IP',
        'HTTP_CF_CONNECTING_IP',  # Cloudflare
        'HTTP_X_CLUSTER_CLIENT_IP',
        'HTTP_FORWARDED_FOR',
        'HTTP_FORWARDED',
        'REMOTE_ADDR',
    ]

    for header in headers_to_check:
        ip_address = request.META.get(header)
        if ip_address:
            # X-Forwarded-For can contain multiple IPs (client, proxy1, proxy2)
            # Take the first one (the original client)
            if ',' in ip_address:
                ip_address = ip_address.split(',')[0].strip()

            # Remove port if present
            if ':' in ip_address and '.' in ip_address:
                # IPv4 with port
                ip_address = ip_address.split(':')[0]

            # Validate IP address format
            if is_valid_ip(ip_address):
                return ip_address

    return None


def is_valid_ip(ip_str: str) -> bool:
    """
    Validate IP address format.

    Args:
        ip_str: String to validate as IP address

    Returns:
        bool: True if valid IPv4 or IPv6 address
    """
    if not ip_str:
        return False

    # Simple validation for IPv4
    if '.' in ip_str:
        parts = ip_str.split('.')
        if len(parts) == 4:
            try:
                return all(0 <= int(part) <= 255 for part in parts)
            except ValueError:
                return False

    # Simple validation for IPv6
    if ':' in ip_str:
        parts = ip_str.split(':')
        if 2 <= len(parts) <= 8:
            try:
                return all(len(part) <= 4 and int(part, 16) >= 0 for part in parts if part)
            except ValueError:
                return False

    return False


def compute_diff(old_dict: Dict[str, Any], new_dict: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """
    Compute the difference between two dictionaries.

    Returns a dictionary of fields that changed, with their old and new values.

    Args:
        old_dict: Dictionary of old values
        new_dict: Dictionary of new values

    Returns:
        dict: Dictionary mapping field names to {'old': value, 'new': value}

    Example:
        >>> old = {'name': 'John', 'age': 30, 'city': 'NYC'}
        >>> new = {'name': 'John', 'age': 31, 'city': 'LA'}
        >>> compute_diff(old, new)
        {'age': {'old': 30, 'new': 31}, 'city': {'old': 'NYC', 'new': 'LA'}}
    """
    changes = {}

    # Find all keys from both dicts
    all_keys = set(old_dict.keys()) | set(new_dict.keys())

    for key in all_keys:
        old_value = old_dict.get(key)
        new_value = new_dict.get(key)

        # Handle different types appropriately
        if isinstance(old_value, (datetime, date)) or isinstance(new_value, (datetime, date)):
            # Convert to string for comparison
            old_str = str(old_value) if old_value else None
            new_str = str(new_value) if new_value else None
            if old_str != new_str:
                changes[key] = {'old': old_str, 'new': new_str}

        elif isinstance(old_value, Decimal) or isinstance(new_value, Decimal):
            # Convert to float for comparison
            old_float = float(old_value) if old_value is not None else None
            new_float = float(new_value) if new_value is not None else None
            if old_float != new_float:
                changes[key] = {'old': old_float, 'new': new_float}

        elif old_value != new_value:
            changes[key] = {'old': old_value, 'new': new_value}

    return changes


def sanitize_sensitive_data(data: Dict[str, Any], sensitive_fields: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Remove or mask sensitive data from dictionary before logging.

    Args:
        data: Dictionary potentially containing sensitive data
        sensitive_fields: List of field names to sanitize

    Returns:
        dict: Sanitized copy of the data
    """
    if sensitive_fields is None:
        # Default list of sensitive field names
        sensitive_fields = [
            'password',
            'password_confirmation',
            'old_password',
            'new_password',
            'token',
            'access_token',
            'refresh_token',
            'api_key',
            'secret',
            'secret_key',
            'private_key',
            'ssn',
            'social_security_number',
            'credit_card',
            'card_number',
            'cvv',
            'pin',
            'authorization',
        ]

    sanitized = data.copy()

    for key in list(sanitized.keys()):
        # Check if key matches sensitive field names (case-insensitive)
        if any(sensitive.lower() in key.lower() for sensitive in sensitive_fields):
            sanitized[key] = '***REDACTED***'

        # Recursively sanitize nested dictionaries
        elif isinstance(sanitized[key], dict):
            sanitized[key] = sanitize_sensitive_data(sanitized[key], sensitive_fields)

        # Recursively sanitize lists of dictionaries
        elif isinstance(sanitized[key], list):
            sanitized[key] = [
                sanitize_sensitive_data(item, sensitive_fields) if isinstance(item, dict) else item
                for item in sanitized[key]
            ]

    return sanitized


def should_log_request(request) -> bool:
    """
    Determine if a request should be automatically logged.

    Args:
        request: Django HttpRequest object

    Returns:
        bool: True if request should be logged
    """
    # Don't log health check endpoints
    if request.path in ['/health/', '/ping/', '/healthz/']:
        return False

    # Don't log static files
    if request.path.startswith('/static/') or request.path.startswith('/media/'):
        return False

    # Don't log GET requests to non-sensitive endpoints
    if request.method == 'GET' and not is_sensitive_endpoint(request.path):
        return False

    # Log all POST, PUT, PATCH, DELETE requests
    if request.method in ['POST', 'PUT', 'PATCH', 'DELETE']:
        return True

    return False


def is_sensitive_endpoint(path: str) -> bool:
    """
    Check if an endpoint is sensitive and should be logged.

    Args:
        path: URL path

    Returns:
        bool: True if endpoint is sensitive
    """
    sensitive_patterns = [
        '/api/v1/users/',
        '/api/v1/agents/',
        '/api/v1/transactions/',
        '/api/v1/commissions/',
        '/api/v1/payments/',
        '/api/v1/payouts/',
        '/api/v1/admin/',
        '/api/v1/auth/',
        '/api/v1/export/',
    ]

    return any(path.startswith(pattern) for pattern in sensitive_patterns)


def serialize_for_audit(obj: Any) -> Any:
    """
    Serialize an object for audit logging.

    Handles Django models, datetime objects, Decimal, etc.

    Args:
        obj: Object to serialize

    Returns:
        Serializable version of the object
    """
    # Use Django's JSON encoder which handles dates, decimals, etc.
    return json.loads(json.dumps(obj, cls=DjangoJSONEncoder))


def extract_model_fields(instance, fields: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Extract field values from a Django model instance.

    Args:
        instance: Django model instance
        fields: List of field names to extract (None for all fields)

    Returns:
        dict: Field names mapped to values
    """
    from django.db import models

    if fields is None:
        # Get all field names except auto-generated ones
        fields = [
            f.name for f in instance._meta.get_fields()
            if isinstance(f, models.Field) and not f.auto_created
        ]

    values = {}
    for field_name in fields:
        try:
            value = getattr(instance, field_name)

            # Handle foreign keys - store the ID
            if hasattr(value, 'pk'):
                value = value.pk

            # Handle datetime and date objects
            if isinstance(value, (datetime, date)):
                value = value.isoformat()

            # Handle Decimal
            elif isinstance(value, Decimal):
                value = float(value)

            values[field_name] = value

        except AttributeError:
            # Field doesn't exist or can't be accessed
            continue

    return values


def mask_pii(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Mask personally identifiable information (PII) in data.

    Args:
        data: Dictionary potentially containing PII

    Returns:
        dict: Data with PII masked
    """
    masked = data.copy()

    pii_fields = ['email', 'phone', 'ssn', 'address', 'name', 'first_name', 'last_name']

    for key, value in masked.items():
        if key.lower() in pii_fields:
            if isinstance(value, str) and value:
                # Mask email
                if '@' in value:
                    username, domain = value.split('@')
                    masked[key] = f"{username[:2]}***@{domain}"
                # Mask phone
                elif any(char.isdigit() for char in value):
                    masked[key] = f"***{value[-4:]}" if len(value) >= 4 else "***"
                # Mask other PII
                else:
                    masked[key] = f"{value[:2]}***"

    return masked


def format_change_summary(changes: Dict[str, Dict[str, Any]]) -> str:
    """
    Format changes dictionary into human-readable summary.

    Args:
        changes: Dictionary of changes from compute_diff

    Returns:
        str: Human-readable change summary
    """
    if not changes:
        return "No changes"

    summaries = []
    for field, change in changes.items():
        old = change.get('old', 'None')
        new = change.get('new', 'None')

        # Format field name (convert snake_case to Title Case)
        field_name = field.replace('_', ' ').title()

        summaries.append(f"{field_name}: {old} → {new}")

    return "; ".join(summaries)


def get_request_metadata(request) -> Dict[str, Any]:
    """
    Extract comprehensive metadata from request.

    Args:
        request: Django HttpRequest object

    Returns:
        dict: Request metadata
    """
    metadata = {
        'method': request.method,
        'path': request.path,
        'user_agent': request.META.get('HTTP_USER_AGENT', ''),
        'referer': request.META.get('HTTP_REFERER', ''),
        'content_type': request.META.get('CONTENT_TYPE', ''),
        'query_params': dict(request.GET),
    }

    # Add geo-location if available
    if hasattr(request, 'geo'):
        metadata['geo'] = {
            'country': getattr(request.geo, 'country', None),
            'city': getattr(request.geo, 'city', None),
        }

    return metadata


def is_suspicious_activity(user, action: str, request=None) -> bool:
    """
    Detect if an action appears suspicious.

    Args:
        user: User performing the action
        action: Action type
        request: Optional request object

    Returns:
        bool: True if activity appears suspicious
    """
    from apps.audit.models import AuditLog
    from datetime import timedelta
    from django.utils import timezone

    # Check for rapid repeated actions
    recent_time = timezone.now() - timedelta(minutes=5)
    recent_count = AuditLog.objects.filter(
        user=user,
        action=action,
        timestamp__gte=recent_time
    ).count()

    # More than 20 of the same action in 5 minutes is suspicious
    if recent_count > 20:
        return True

    # Check for multiple failed login attempts
    if action == 'user.login_failed':
        failed_logins = AuditLog.objects.filter(
            user_email=user.email if user else '',
            action='user.login_failed',
            timestamp__gte=recent_time
        ).count()

        if failed_logins >= 5:
            return True

    # Check for IP address changes
    if request and user:
        current_ip = get_client_ip(request)
        last_log = AuditLog.objects.filter(user=user).first()

        if last_log and last_log.ip_address and current_ip:
            if last_log.ip_address != current_ip:
                # IP changed - could be suspicious
                time_since_last = timezone.now() - last_log.timestamp
                if time_since_last < timedelta(minutes=10):
                    # IP changed within 10 minutes - very suspicious
                    return True

    return False
