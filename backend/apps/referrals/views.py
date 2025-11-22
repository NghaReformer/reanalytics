"""
Views for referrals app
"""

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Sum, Count, Avg
from .models import ReferralClick, ReferralLinkPerformance
from .serializers import (
    ReferralClickSerializer,
    ReferralClickListSerializer,
    ReferralLinkPerformanceSerializer
)


class ReferralClickViewSet(viewsets.ModelViewSet):
    """
    ViewSet for referral click tracking.

    Endpoints:
    - list: GET /api/v1/referrals/referrals/
    - create: POST /api/v1/referrals/referrals/
    - retrieve: GET /api/v1/referrals/referrals/{id}/
    - update: PATCH /api/v1/referrals/referrals/{id}/
    - destroy: DELETE /api/v1/referrals/referrals/{id}/
    - stats: GET /api/v1/referrals/referrals/stats/
    - my_clicks: GET /api/v1/referrals/referrals/my-clicks/
    """

    queryset = ReferralClick.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    search_fields = [
        'click_id',
        'agent__agent_code',
        'agent__user__email',
        'country_name',
        'city',
        'utm_source',
        'utm_campaign'
    ]
    filterset_fields = [
        'agent',
        'converted',
        'status',
        'device_type',
        'country_code',
        'utm_source',
        'utm_campaign',
        'is_unique_visitor',
        'is_bot'
    ]
    ordering_fields = [
        'clicked_at',
        'converted_at',
        'conversion_value',
        'time_to_conversion_seconds'
    ]
    ordering = ['-clicked_at']

    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'list':
            return ReferralClickListSerializer
        return ReferralClickSerializer

    def get_permissions(self):
        """Set permissions based on action"""
        if self.action in ['list', 'retrieve', 'my_clicks', 'stats']:
            return [permissions.IsAuthenticated()]
        elif self.action in ['create', 'update', 'partial_update']:
            return [permissions.IsAdminUser()]
        elif self.action == 'destroy':
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        """Optimize queryset and filter for agents"""
        queryset = ReferralClick.objects.select_related(
            'agent__user', 'customer', 'transaction'
        )

        # If user is an agent, filter to their clicks
        if hasattr(self.request.user, 'agent_profile') and not self.request.user.is_staff:
            agent = self.request.user.agent_profile
            queryset = queryset.filter(agent=agent)

        return queryset

    @action(detail=False, methods=['get'])
    def my_clicks(self, request):
        """Get referral clicks for authenticated agent"""
        if not hasattr(request.user, 'agent_profile'):
            return Response(
                {'detail': 'You are not registered as an agent.'},
                status=status.HTTP_403_FORBIDDEN
            )

        agent = request.user.agent_profile
        clicks = self.get_queryset().filter(agent=agent)

        # Apply pagination
        page = self.paginate_queryset(clicks)
        if page is not None:
            serializer = ReferralClickListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = ReferralClickListSerializer(clicks, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAdminUser])
    def stats(self, request):
        """Get referral click statistics (admin only)"""
        queryset = self.get_queryset()

        stats = {
            'total_clicks': queryset.count(),
            'unique_visitors': queryset.filter(is_unique_visitor=True).count(),
            'bot_clicks': queryset.filter(is_bot=True).count(),
            'total_conversions': queryset.filter(converted=True).count(),
            'pending_clicks': queryset.filter(status='pending').count(),
            'converted_clicks': queryset.filter(status='converted').count(),
            'expired_clicks': queryset.filter(status='expired').count(),
        }

        # Conversion metrics
        conversions = queryset.filter(converted=True)
        if conversions.exists():
            conversion_stats = conversions.aggregate(
                total_value=Sum('conversion_value'),
                avg_value=Avg('conversion_value'),
                avg_time=Avg('time_to_conversion_seconds')
            )
            stats['total_conversion_value'] = float(conversion_stats['total_value'] or 0)
            stats['average_conversion_value'] = float(conversion_stats['avg_value'] or 0)
            stats['average_time_to_conversion_seconds'] = int(conversion_stats['avg_time'] or 0)

            # Conversion rate
            if stats['total_clicks'] > 0:
                stats['conversion_rate'] = round(
                    (stats['total_conversions'] / stats['total_clicks']) * 100, 2
                )
            else:
                stats['conversion_rate'] = 0
        else:
            stats['total_conversion_value'] = 0
            stats['average_conversion_value'] = 0
            stats['average_time_to_conversion_seconds'] = 0
            stats['conversion_rate'] = 0

        # Top countries
        top_countries = queryset.values('country_name').annotate(
            count=Count('id')
        ).order_by('-count')[:5]
        stats['top_countries'] = list(top_countries)

        # Top sources
        top_sources = queryset.values('utm_source').annotate(
            count=Count('id')
        ).order_by('-count')[:5]
        stats['top_utm_sources'] = list(top_sources)

        return Response(stats)


class ReferralLinkPerformanceViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for referral link performance metrics.

    Endpoints:
    - list: GET /api/v1/referrals/performance/
    - retrieve: GET /api/v1/referrals/performance/{id}/
    - by_agent: GET /api/v1/referrals/performance/by-agent/
    """

    queryset = ReferralLinkPerformance.objects.all()
    serializer_class = ReferralLinkPerformanceSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['agent', 'period_type']
    ordering_fields = ['period_start', 'total_clicks', 'total_conversions', 'conversion_rate']
    ordering = ['-period_start']

    def get_queryset(self):
        """Optimize queryset and filter for agents"""
        queryset = ReferralLinkPerformance.objects.select_related('agent__user')

        # If user is an agent, filter to their performance
        if hasattr(self.request.user, 'agent_profile') and not self.request.user.is_staff:
            agent = self.request.user.agent_profile
            queryset = queryset.filter(agent=agent)

        return queryset

    @action(detail=False, methods=['get'])
    def by_agent(self, request):
        """Get performance metrics for authenticated agent"""
        if not hasattr(request.user, 'agent_profile'):
            return Response(
                {'detail': 'You are not registered as an agent.'},
                status=status.HTTP_403_FORBIDDEN
            )

        agent = request.user.agent_profile
        performance = self.get_queryset().filter(agent=agent)

        # Apply pagination
        page = self.paginate_queryset(performance)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(performance, many=True)
        return Response(serializer.data)
