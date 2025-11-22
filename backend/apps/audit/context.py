"""
Context management for audit logging.

Provides middleware to store current request in thread-local storage
so signals can access it for automatic audit logging.
"""
import threading
from django.utils.deprecation import MiddlewareMixin

# Thread-local storage
_thread_locals = threading.local()


def get_current_request():
    """
    Get current request from thread-local storage.

    Returns:
        HttpRequest or None: Current request if available
    """
    return getattr(_thread_locals, 'request', None)


def set_current_request(request):
    """
    Store current request in thread-local storage.

    Args:
        request: Django HttpRequest object
    """
    _thread_locals.request = request


def clear_current_request():
    """Clear current request from thread-local storage."""
    if hasattr(_thread_locals, 'request'):
        delattr(_thread_locals, 'request')


class RequestContextMiddleware(MiddlewareMixin):
    """
    Middleware to store current request in thread-local storage.

    This allows signals to access request context for audit logging
    without explicitly passing the request.
    """

    def process_request(self, request):
        """Store request in thread-local storage."""
        set_current_request(request)
        return None

    def process_response(self, request, response):
        """Clear request from thread-local storage."""
        clear_current_request()
        return response

    def process_exception(self, request, exception):
        """Clear request from thread-local storage on exception."""
        clear_current_request()
        return None
