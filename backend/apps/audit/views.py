"""
API views for audit logging.

Provides REST API endpoints for viewing audit logs, data access logs,
and audit analytics.
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta

from apps.audit.models import AuditLog, DataAccessLog
from apps.audit.serializers import (
    AuditLogSerializer,
    AuditLogListSerializer,
    DataAccessLogSerializer,
    AuditAnalyticsSerializer,
    AuditReviewSerializer,
)
from apps.audit.services import AuditQueryHelper
from apps.audit.permissions import AuditPermission


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for audit logs.

    Provides endpoints to view audit logs. Only admins can view all logs.
    Regular users can only view their own activity.

    Endpoints:
        GET /api/v1/audit/logs/ - List audit logs
        GET /api/v1/audit/logs/{id}/ - Get audit log detail
        GET /api/v1/audit/logs/my-activity/ - Get current user's activity
        GET /api/v1/audit/logs/resource-history/ - Get history for a resource
        POST /api/v1/audit/logs/{id}/review/ - Mark log as reviewed (admin only)
    """

    permission_classes = [IsAuthenticated, AuditPermission]
    filterset_fields = ['action', 'severity', 'success', 'reviewed', 'resource_type']
    search_fields = ['user_email', 'action', 'resource_id', 'ip_address']
    ordering_fields = ['timestamp', 'severity', 'action']
    ordering = ['-timestamp']

    def get_queryset(self):
        """
        Get queryset based on user permissions.

        Admins can see all logs, regular users only see their own.
        """
        user = self.request.user

        # Admins see everything
        if user.is_staff or user.is_superuser:
            queryset = AuditLog.objects.all()
        else:
            # Regular users see only their own activity
            queryset = AuditLog.objects.filter(user=user)

        # Apply filters
        action = self.request.query_params.get('action')
        if action:
            queryset = queryset.filter(action=action)

        severity = self.request.query_params.get('severity')
        if severity:
            queryset = queryset.filter(severity=severity)

        success = self.request.query_params.get('success')
        if success is not None:
            queryset = queryset.filter(success=success.lower() == 'true')

        resource_type = self.request.query_params.get('resource_type')
        if resource_type:
            queryset = queryset.filter(resource_type=resource_type)

        # Date range filtering
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')

        if start_date:
            queryset = queryset.filter(timestamp__gte=start_date)
        if end_date:
            queryset = queryset.filter(timestamp__lte=end_date)

        return queryset.select_related('user', 'reviewed_by')

    def get_serializer_class(self):
        """
        Return appropriate serializer based on action.

        Use lightweight serializer for list view, full serializer for detail.
        """
        if self.action == 'list':
            return AuditLogListSerializer
        return AuditLogSerializer

    @action(detail=False, methods=['get'])
    def my_activity(self, request):
        """
        Get current user's own activity log.

        Query params:
            - days: Number of days to look back (default: 30)
        """
        days = int(request.query_params.get('days', 30))
        logs = AuditQueryHelper.get_user_activity(request.user, days=days)

        page = self.paginate_queryset(logs)
        if page is not None:
            serializer = AuditLogListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = AuditLogListSerializer(logs, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def resource_history(self, request):
        """
        Get audit history for a specific resource.

        Query params:
            - resource_type: Type of resource (e.g., 'transaction')
            - resource_id: ID of the resource

        Requires admin permission.
        """
        if not (request.user.is_staff or request.user.is_superuser):
            return Response(
                {'detail': 'Admin permission required'},
                status=status.HTTP_403_FORBIDDEN
            )

        resource_type = request.query_params.get('resource_type')
        resource_id = request.query_params.get('resource_id')

        if not resource_type or not resource_id:
            return Response(
                {'detail': 'resource_type and resource_id are required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        logs = AuditLog.objects.filter(
            resource_type=resource_type,
            resource_id=resource_id
        ).order_by('-timestamp')

        page = self.paginate_queryset(logs)
        if page is not None:
            serializer = AuditLogSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = AuditLogSerializer(logs, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def review(self, request, pk=None):
        """
        Mark an audit log as reviewed.

        Admin only. Adds review notes and marks as reviewed.
        """
        audit_log = self.get_object()

        serializer = AuditReviewSerializer(
            audit_log,
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            'detail': 'Audit log marked as reviewed',
            'reviewed_at': audit_log.reviewed_at,
            'reviewed_by': audit_log.reviewed_by.email,
        })

    @action(detail=False, methods=['get'], permission_classes=[IsAdminUser])
    def failed_actions(self, request):
        """
        Get recent failed actions.

        Query params:
            - hours: Number of hours to look back (default: 24)
        """
        hours = int(request.query_params.get('hours', 24))
        logs = AuditQueryHelper.get_failed_actions(hours=hours)

        page = self.paginate_queryset(logs)
        if page is not None:
            serializer = AuditLogSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = AuditLogSerializer(logs, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[IsAdminUser])
    def security_events(self, request):
        """
        Get security events.

        Query params:
            - severity: Minimum severity (default: 'warning')
            - days: Number of days to look back (default: 7)
        """
        severity = request.query_params.get('severity', 'warning')
        days = int(request.query_params.get('days', 7))
        logs = AuditQueryHelper.get_security_events(severity=severity, days=days)

        page = self.paginate_queryset(logs)
        if page is not None:
            serializer = AuditLogSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = AuditLogSerializer(logs, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[IsAdminUser])
    def unreviewed_critical(self, request):
        """
        Get unreviewed critical events.

        Admin only. Returns critical events that haven't been reviewed.
        """
        logs = AuditQueryHelper.get_unreviewed_critical_events()

        page = self.paginate_queryset(logs)
        if page is not None:
            serializer = AuditLogSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = AuditLogSerializer(logs, many=True)
        return Response(serializer.data)


class DataAccessLogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for data access logs.

    Provides endpoints to view data access logs for GDPR compliance.

    Endpoints:
        GET /api/v1/audit/data-access/ - List data access logs
        GET /api/v1/audit/data-access/{id}/ - Get data access log detail
        GET /api/v1/audit/data-access/my-access/ - Get current user's data access
    """

    serializer_class = DataAccessLogSerializer
    permission_classes = [IsAuthenticated, AuditPermission]
    filterset_fields = ['access_type', 'resource_type']
    search_fields = ['user_email', 'resource_id', 'reason']
    ordering_fields = ['timestamp']
    ordering = ['-timestamp']

    def get_queryset(self):
        """
        Get queryset based on user permissions.

        Admins see all, regular users see only their own.
        """
        user = self.request.user

        if user.is_staff or user.is_superuser:
            queryset = DataAccessLog.objects.all()
        else:
            queryset = DataAccessLog.objects.filter(user=user)

        # Date range filtering
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')

        if start_date:
            queryset = queryset.filter(timestamp__gte=start_date)
        if end_date:
            queryset = queryset.filter(timestamp__lte=end_date)

        return queryset.select_related('user')

    @action(detail=False, methods=['get'])
    def my_access(self, request):
        """
        Get current user's own data access log.

        Query params:
            - days: Number of days to look back (default: 30)
        """
        days = int(request.query_params.get('days', 30))
        logs = AuditQueryHelper.get_data_access_logs(user=request.user, days=days)

        page = self.paginate_queryset(logs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(logs, many=True)
        return Response(serializer.data)


class AuditAnalyticsViewSet(viewsets.ViewSet):
    """
    ViewSet for audit analytics.

    Provides aggregated statistics and insights from audit logs.

    Endpoints:
        GET /api/v1/audit/analytics/ - Get audit analytics dashboard
    """

    permission_classes = [IsAdminUser]

    def list(self, request):
        """
        Get audit analytics dashboard data.

        Query params:
            - days: Number of days to analyze (default: 30)
        """
        days = int(request.query_params.get('days', 30))
        since = timezone.now() - timedelta(days=days)

        # Get basic statistics
        total_logs = AuditLog.objects.filter(timestamp__gte=since).count()
        failed_actions = AuditLog.objects.filter(timestamp__gte=since, success=False).count()
        security_events = AuditLog.objects.filter(
            timestamp__gte=since,
            action__startswith='security.'
        ).count()
        critical_events = AuditLog.objects.filter(
            timestamp__gte=since,
            severity='critical'
        ).count()
        unreviewed_critical = AuditLog.objects.filter(
            severity='critical',
            reviewed=False
        ).count()

        # Top users by activity
        top_users = list(
            AuditLog.objects.filter(timestamp__gte=since)
            .exclude(user__isnull=True)
            .values('user_email')
            .annotate(count=Count('id'))
            .order_by('-count')[:10]
        )

        # Top actions
        top_actions = list(
            AuditLog.objects.filter(timestamp__gte=since)
            .values('action')
            .annotate(count=Count('id'))
            .order_by('-count')[:10]
        )

        # Actions by day
        from django.db.models.functions import TruncDate
        actions_by_day = list(
            AuditLog.objects.filter(timestamp__gte=since)
            .annotate(date=TruncDate('timestamp'))
            .values('date')
            .annotate(count=Count('id'))
            .order_by('date')
        )

        # Severity breakdown
        severity_breakdown = dict(
            AuditLog.objects.filter(timestamp__gte=since)
            .values('severity')
            .annotate(count=Count('id'))
            .values_list('severity', 'count')
        )

        data = {
            'total_logs': total_logs,
            'failed_actions': failed_actions,
            'security_events': security_events,
            'critical_events': critical_events,
            'unreviewed_critical': unreviewed_critical,
            'top_users': top_users,
            'top_actions': top_actions,
            'actions_by_day': actions_by_day,
            'severity_breakdown': severity_breakdown,
        }

        serializer = AuditAnalyticsSerializer(data)
        return Response(serializer.data)
