"""
Webhook Security Decorators and Utilities

Provides additional security layers for webhook endpoints:
1. IP whitelisting for Stripe/PayPal webhook sources
2. Rate limiting for webhook endpoints
3. Signature verification (already implemented in views)
"""
import logging
from functools import wraps
from django.http import HttpResponse
from django.core.cache import cache
from django.conf import settings

logger = logging.getLogger(__name__)

# Stripe webhook IP ranges (as of 2025)
# Source: https://stripe.com/docs/ips
STRIPE_WEBHOOK_IPS = [
    # Stripe webhook servers
    '3.18.12.63/32',
    '3.130.192.231/32',
    '13.235.14.237/32',
    '13.235.122.149/32',
    '18.211.135.69/32',
    '35.154.171.200/32',
    '52.15.183.38/32',
    '54.187.174.169/32',
    '54.187.205.235/32',
    '54.187.216.72/32',
]

# PayPal webhook IP ranges (as of 2025)
# Source: https://developer.paypal.com/api/nvp-soap/ipn/IPNIntro/#ipn-protocol-and-architecture
PAYPAL_WEBHOOK_IPS = [
    # PayPal IPN/Webhook servers
    '173.0.80.0/20',
    '64.4.240.0/20',
    '66.211.168.0/22',
    '147.75.0.0/16',
]


def get_client_ip(request):
    """
    Get client IP address from request, considering proxies

    SECURITY: Properly handles X-Forwarded-For to prevent IP spoofing
    Only trusts proxy headers if NUM_PROXIES is configured
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    
    if x_forwarded_for:
        # Get the number of proxies we trust (configured in settings)
        num_proxies = getattr(settings, 'NUM_PROXIES', 0)
        
        if num_proxies > 0:
            # Split and get the IP from the trusted proxy
            # Format: client, proxy1, proxy2, ..., proxyn
            # We want the IP that's num_proxies positions from the right
            ips = [ip.strip() for ip in x_forwarded_for.split(',')]
            if len(ips) >= num_proxies:
                # Get the IP num_proxies positions from the end
                return ips[-(num_proxies)]
        
        # If NUM_PROXIES is 0 or configuration is wrong, use direct IP
        return request.META.get('REMOTE_ADDR')
    
    # No proxy, use direct connection IP
    return request.META.get('REMOTE_ADDR')


def is_ip_in_range(ip, ip_ranges):
    """
    Check if IP address is within any of the specified CIDR ranges

    Args:
        ip: IP address string (e.g., "192.168.1.1")
        ip_ranges: List of CIDR notation strings (e.g., ["192.168.0.0/16"])

    Returns:
        bool: True if IP is in any of the ranges
    """
    from ipaddress import ip_address, ip_network
    
    try:
        ip_obj = ip_address(ip)
        
        for ip_range in ip_ranges:
            network = ip_network(ip_range, strict=False)
            if ip_obj in network:
                return True
        
        return False
    
    except ValueError as e:
        logger.error(f"Invalid IP address or range: {ip}, {ip_ranges}, error: {str(e)}")
        return False


def webhook_ip_whitelist(allowed_ips):
    """
    Decorator to whitelist IP addresses for webhook endpoints

    Usage:
        @webhook_ip_whitelist(STRIPE_WEBHOOK_IPS)
        def stripe_webhook(request):
            ...

    Args:
        allowed_ips: List of IP addresses or CIDR ranges

    SECURITY:
    - Rejects requests from IPs not in whitelist
    - Logs all rejected attempts as security events
    - Can be disabled in development by setting WEBHOOK_IP_WHITELIST_ENABLED=False
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(request, *args, **kwargs):
            # Allow bypass in development/testing if configured
            if not getattr(settings, 'WEBHOOK_IP_WHITELIST_ENABLED', True):
                logger.warning("Webhook IP whitelisting is DISABLED - development mode only!")
                return view_func(request, *args, **kwargs)
            
            # Get client IP
            client_ip = get_client_ip(request)
            
            if not client_ip:
                logger.error(
                    "Webhook request with no IP address",
                    extra={'security_event': True}
                )
                return HttpResponse("IP address required", status=403)
            
            # Check if IP is in whitelist
            if not is_ip_in_range(client_ip, allowed_ips):
                logger.error(
                    f"Webhook request from non-whitelisted IP: {client_ip}",
                    extra={
                        'security_event': True,
                        'ip_address': client_ip,
                        'user_agent': request.META.get('HTTP_USER_AGENT'),
                        'path': request.path
                    }
                )
                return HttpResponse("Forbidden - IP not whitelisted", status=403)
            
            # IP is whitelisted, proceed
            logger.info(f"Webhook request from whitelisted IP: {client_ip}")
            return view_func(request, *args, **kwargs)
        
        return wrapped_view
    return decorator


def webhook_rate_limit(max_requests=100, window_seconds=60):
    """
    Rate limiting decorator for webhook endpoints

    Limits requests per IP address to prevent abuse/DDoS

    Usage:
        @webhook_rate_limit(max_requests=100, window_seconds=60)
        def stripe_webhook(request):
            ...

    Args:
        max_requests: Maximum requests allowed in the time window
        window_seconds: Time window in seconds

    SECURITY:
    - Prevents webhook endpoint abuse
    - Per-IP rate limiting
    - Uses Redis cache for distributed rate limiting
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(request, *args, **kwargs):
            # Get client IP
            client_ip = get_client_ip(request)
            
            if not client_ip:
                return HttpResponse("IP address required", status=403)
            
            # Create cache key for this IP
            cache_key = f"webhook_ratelimit:{request.path}:{client_ip}"
            
            # Get current request count
            request_count = cache.get(cache_key, 0)
            
            # Check if limit exceeded
            if request_count >= max_requests:
                logger.warning(
                    f"Webhook rate limit exceeded for IP {client_ip}: {request_count}/{max_requests}",
                    extra={
                        'security_event': True,
                        'ip_address': client_ip,
                        'path': request.path
                    }
                )
                return HttpResponse("Rate limit exceeded", status=429)
            
            # Increment counter
            if request_count == 0:
                # First request in window, set with expiry
                cache.set(cache_key, 1, window_seconds)
            else:
                # Increment existing counter
                cache.incr(cache_key)
            
            # Proceed with request
            return view_func(request, *args, **kwargs)
        
        return wrapped_view
    return decorator


# Convenience decorators with pre-configured IP ranges
def stripe_webhook_security(view_func):
    """
    Combined security decorator for Stripe webhooks
    Applies IP whitelisting and rate limiting
    """
    @wraps(view_func)
    @webhook_ip_whitelist(STRIPE_WEBHOOK_IPS)
    @webhook_rate_limit(max_requests=200, window_seconds=60)  # Stripe can send bursts
    def wrapped_view(request, *args, **kwargs):
        return view_func(request, *args, **kwargs)
    return wrapped_view


def paypal_webhook_security(view_func):
    """
    Combined security decorator for PayPal webhooks
    Applies IP whitelisting and rate limiting
    """
    @wraps(view_func)
    @webhook_ip_whitelist(PAYPAL_WEBHOOK_IPS)
    @webhook_rate_limit(max_requests=200, window_seconds=60)  # PayPal can send bursts
    def wrapped_view(request, *args, **kwargs):
        return view_func(request, *args, **kwargs)
    return wrapped_view
