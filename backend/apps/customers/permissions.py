"""
Custom permissions for customers app
"""

from rest_framework import permissions


class IsOwnerOrAdmin(permissions.BasePermission):
    """
    Custom permission to only allow owners of an object or admins to edit it.
    """

    def has_object_permission(self, request, view, obj):
        # Admin users have full access
        if request.user.is_staff:
            return True

        # Check if user is the customer owner
        if hasattr(obj, 'user') and obj.user == request.user:
            return True

        return False


class IsAgentOrAdmin(permissions.BasePermission):
    """
    Permission to allow agents to view their referred customers.
    """

    def has_object_permission(self, request, view, obj):
        # Admin users have full access
        if request.user.is_staff:
            return True

        # Check if user is an agent and this is their customer
        try:
            agent = request.user.agent_profile
            if hasattr(obj, 'referred_by_agent') and obj.referred_by_agent == agent:
                return True
        except AttributeError:
            pass

        return False


class CanManageAgentApplications(permissions.BasePermission):
    """
    Permission to manage agent applications (admin only).
    """

    def has_permission(self, request, view):
        return request.user.is_staff
