"""
Permissions for audit logging API.

Defines who can view and manage audit logs.
"""
from rest_framework import permissions


class AuditPermission(permissions.BasePermission):
    """
    Permission class for audit logs.

    Rules:
    - Admins (staff/superuser) can view all audit logs
    - Regular users can only view their own activity
    - No one can create, update, or delete audit logs via API
    """

    def has_permission(self, request, view):
        """Check if user has permission to access audit logs."""
        # Must be authenticated
        if not request.user or not request.user.is_authenticated:
            return False

        # Only read operations allowed (no create/update/delete)
        if request.method not in permissions.SAFE_METHODS:
            # Only admins can perform review actions
            return request.user.is_staff or request.user.is_superuser

        return True

    def has_object_permission(self, request, view, obj):
        """Check if user has permission to view specific audit log."""
        # Admins can view all logs
        if request.user.is_staff or request.user.is_superuser:
            return True

        # Regular users can only view their own logs
        return obj.user == request.user
