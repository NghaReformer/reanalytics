"""
Decorators for audit logging in views and functions.

Provides decorators to automatically log actions performed in views
without requiring explicit audit log calls.
"""
from functools import wraps
from typing import Callable, Optional, Dict, Any

from apps.audit.services import AuditLogger


def audit_action(
    action_name: str,
    severity: str = 'info',
    resource_getter: Optional[Callable] = None,
    track_changes: bool = False,
    metadata_getter: Optional[Callable] = None,
):
    """
    Decorator to audit view actions.

    This decorator automatically creates an audit log when a view is called,
    tracking success, failure, and optionally the affected resource.

    Args:
        action_name: Name of the action (e.g., 'commission.approved')
        severity: Severity level ('info', 'warning', 'error', 'critical')
        resource_getter: Function to extract resource from view args/kwargs
        track_changes: Whether to track before/after changes
        metadata_getter: Function to extract additional metadata

    Returns:
        Decorated function

    Example:
        @audit_action('commission.approved')
        def approve_commission(request, commission_id):
            commission = Commission.objects.get(id=commission_id)
            commission.approve()
            return JsonResponse({'status': 'approved'})

        # With resource tracking
        @audit_action(
            'commission.approved',
            resource_getter=lambda *args, **kwargs: Commission.objects.get(id=kwargs['commission_id'])
        )
        def approve_commission(request, commission_id):
            ...

        # With metadata
        @audit_action(
            'transaction.created',
            metadata_getter=lambda request, *args, **kwargs: {'amount': request.data.get('amount')}
        )
        def create_transaction(request):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            # Get resource if getter provided
            resource = None
            old_values = None
            if resource_getter:
                try:
                    resource = resource_getter(request, *args, **kwargs)
                    # Track old values if requested
                    if track_changes and resource:
                        from apps.audit.utils import extract_model_fields
                        old_values = extract_model_fields(resource)
                except Exception:
                    # Resource getter failed, continue without resource
                    pass

            # Get metadata if getter provided
            metadata = {}
            if metadata_getter:
                try:
                    metadata = metadata_getter(request, *args, **kwargs)
                except Exception:
                    pass

            # Execute view
            success = True
            error_message = ''
            new_values = None

            try:
                result = view_func(request, *args, **kwargs)

                # Get new values if tracking changes
                if track_changes and resource:
                    try:
                        # Refresh from database to get updated values
                        resource.refresh_from_db()
                        from apps.audit.utils import extract_model_fields
                        new_values = extract_model_fields(resource)
                    except Exception:
                        pass

                # Log successful action
                AuditLogger.log(
                    action=action_name,
                    user=request.user if hasattr(request, 'user') else None,
                    resource=resource,
                    old_values=old_values,
                    new_values=new_values,
                    success=True,
                    request=request,
                    metadata=metadata,
                    severity=severity,
                )

                return result

            except Exception as e:
                # Log failed action
                AuditLogger.log(
                    action=action_name,
                    user=request.user if hasattr(request, 'user') else None,
                    resource=resource,
                    success=False,
                    error_message=str(e),
                    request=request,
                    metadata=metadata,
                    severity='error',
                )
                raise

        return wrapper
    return decorator


def audit_data_access(
    access_type: str,
    resource_getter: Callable,
    fields_accessed: Optional[list] = None,
    reason: str = '',
):
    """
    Decorator to log access to sensitive data.

    Used for GDPR compliance and tracking access to PII and financial data.

    Args:
        access_type: Type of access ('view', 'export', 'download')
        resource_getter: Function to extract resource from view args/kwargs
        fields_accessed: List of sensitive fields being accessed
        reason: Business justification for access

    Returns:
        Decorated function

    Example:
        @audit_data_access(
            access_type='export',
            resource_getter=lambda *args, **kwargs: Customer.objects.get(id=kwargs['customer_id']),
            fields_accessed=['ssn', 'bank_account'],
            reason='Customer data export request'
        )
        def export_customer_data(request, customer_id):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            # Get resource
            resource = None
            try:
                resource = resource_getter(request, *args, **kwargs)
            except Exception:
                pass

            # Execute view
            result = view_func(request, *args, **kwargs)

            # Log data access
            if resource:
                AuditLogger.log_data_access(
                    user=request.user if hasattr(request, 'user') else None,
                    resource=resource,
                    access_type=access_type,
                    fields_accessed=fields_accessed,
                    reason=reason,
                    request=request,
                )

            return result

        return wrapper
    return decorator


def audit_bulk_action(action_name: str, count_getter: Callable):
    """
    Decorator to log bulk actions.

    Args:
        action_name: Name of the bulk action
        count_getter: Function to extract affected count from result

    Returns:
        Decorated function

    Example:
        @audit_bulk_action(
            'commission.bulk_approved',
            count_getter=lambda result: result['approved_count']
        )
        def bulk_approve_commissions(request):
            # Approve multiple commissions
            approved_count = ...
            return {'approved_count': approved_count}
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            # Execute view
            result = view_func(request, *args, **kwargs)

            # Get affected count
            try:
                affected_count = count_getter(result)
                resource_type = action_name.split('.')[0]  # Extract type from action

                AuditLogger.log_bulk_action(
                    action=action_name,
                    user=request.user if hasattr(request, 'user') else None,
                    affected_count=affected_count,
                    resource_type=resource_type,
                    request=request,
                )
            except Exception:
                # Count getter failed, log without count
                AuditLogger.log(
                    action=action_name,
                    user=request.user if hasattr(request, 'user') else None,
                    request=request,
                    metadata={'bulk_action': True},
                )

            return result

        return wrapper
    return decorator


def audit_on_success(action_name: str, severity: str = 'info'):
    """
    Decorator to audit only successful actions.

    Args:
        action_name: Name of the action
        severity: Severity level

    Returns:
        Decorated function

    Example:
        @audit_on_success('payment.processed')
        def process_payment(request):
            # Process payment
            return JsonResponse({'status': 'success'})
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            result = view_func(request, *args, **kwargs)

            # Log successful action
            AuditLogger.log(
                action=action_name,
                user=request.user if hasattr(request, 'user') else None,
                request=request,
                success=True,
                severity=severity,
            )

            return result

        return wrapper
    return decorator


def audit_method(action_name: str, severity: str = 'info'):
    """
    Decorator for class-based view methods.

    Args:
        action_name: Name of the action
        severity: Severity level

    Returns:
        Decorated method

    Example:
        class CommissionViewSet(viewsets.ModelViewSet):
            @audit_method('commission.approved')
            @action(detail=True, methods=['post'])
            def approve(self, request, pk=None):
                commission = self.get_object()
                commission.approve()
                return Response({'status': 'approved'})
    """
    def decorator(method):
        @wraps(method)
        def wrapper(self, request, *args, **kwargs):
            # Try to get the object if this is a detail action
            resource = None
            try:
                if hasattr(self, 'get_object'):
                    resource = self.get_object()
            except Exception:
                pass

            success = True
            error_message = ''

            try:
                result = method(self, request, *args, **kwargs)

                AuditLogger.log(
                    action=action_name,
                    user=request.user if hasattr(request, 'user') else None,
                    resource=resource,
                    success=True,
                    request=request,
                    severity=severity,
                )

                return result

            except Exception as e:
                AuditLogger.log(
                    action=action_name,
                    user=request.user if hasattr(request, 'user') else None,
                    resource=resource,
                    success=False,
                    error_message=str(e),
                    request=request,
                    severity='error',
                )
                raise

        return wrapper
    return decorator


def audit_function(action_name: str, severity: str = 'info', user_getter: Optional[Callable] = None):
    """
    Decorator for standalone functions (not views).

    Args:
        action_name: Name of the action
        severity: Severity level
        user_getter: Function to extract user from args/kwargs

    Returns:
        Decorated function

    Example:
        @audit_function(
            'commission.calculated',
            user_getter=lambda *args, **kwargs: kwargs.get('user')
        )
        def calculate_commission(transaction, user=None):
            # Calculate commission
            return commission
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Get user if getter provided
            user = None
            if user_getter:
                try:
                    user = user_getter(*args, **kwargs)
                except Exception:
                    pass

            success = True
            error_message = ''

            try:
                result = func(*args, **kwargs)

                AuditLogger.log(
                    action=action_name,
                    user=user,
                    success=True,
                    severity=severity,
                )

                return result

            except Exception as e:
                AuditLogger.log(
                    action=action_name,
                    user=user,
                    success=False,
                    error_message=str(e),
                    severity='error',
                )
                raise

        return wrapper
    return decorator
