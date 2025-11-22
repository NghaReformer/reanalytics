"""
Views for core app
"""

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from django.utils import timezone
from django.db import connection
from drf_spectacular.utils import extend_schema, OpenApiResponse

from .models import SystemBranding, SystemConfig
from .serializers import (
    SystemBrandingSerializer,
    SystemBrandingPublicSerializer,
    SystemConfigSerializer,
    SystemConfigPublicSerializer
)


class SystemBrandingViewSet(viewsets.ViewSet):
    """
    ViewSet for system branding (singleton).

    Endpoints:
    - retrieve: GET /api/v1/branding/
    - update: PUT /api/v1/branding/
    - partial_update: PATCH /api/v1/branding/
    - public: GET /api/v1/branding/public/
    """

    def get_permissions(self):
        """Allow public access to public endpoint, admin for updates"""
        if self.action == 'public':
            return [permissions.AllowAny()]
        elif self.action in ['update', 'partial_update']:
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticated()]

    def retrieve(self, request):
        """Get system branding configuration"""
        branding = SystemBranding.load()
        serializer = SystemBrandingSerializer(branding)
        return Response(serializer.data)

    def update(self, request):
        """Update system branding configuration (admin only)"""
        branding = SystemBranding.load()
        serializer = SystemBrandingSerializer(branding, data=request.data)
        if serializer.is_valid():
            serializer.save(updated_by=request.user)
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request):
        """Partially update system branding configuration (admin only)"""
        branding = SystemBranding.load()
        serializer = SystemBrandingSerializer(branding, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save(updated_by=request.user)
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'], permission_classes=[permissions.AllowAny])
    def public(self, request):
        """Get public branding configuration (no auth required)"""
        branding = SystemBranding.load()
        serializer = SystemBrandingPublicSerializer(branding)
        return Response(serializer.data)


class SystemConfigViewSet(viewsets.ViewSet):
    """
    ViewSet for system configuration (singleton).

    Endpoints:
    - retrieve: GET /api/v1/config/
    - update: PUT /api/v1/config/
    - partial_update: PATCH /api/v1/config/
    - public: GET /api/v1/config/public/
    - commission_rates: GET /api/v1/config/commission-rates/
    """

    def get_permissions(self):
        """Allow public access to public endpoint, admin for updates"""
        if self.action in ['public', 'commission_rates']:
            return [permissions.AllowAny()]
        elif self.action in ['update', 'partial_update']:
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticated()]

    def retrieve(self, request):
        """Get system configuration"""
        config = SystemConfig.load()
        serializer = SystemConfigSerializer(config)
        return Response(serializer.data)

    def update(self, request):
        """Update system configuration (admin only)"""
        config = SystemConfig.load()
        serializer = SystemConfigSerializer(config, data=request.data)
        if serializer.is_valid():
            serializer.save(updated_by=request.user)
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request):
        """Partially update system configuration (admin only)"""
        config = SystemConfig.load()
        serializer = SystemConfigSerializer(config, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save(updated_by=request.user)
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'], permission_classes=[permissions.AllowAny])
    def public(self, request):
        """Get public system configuration (no auth required)"""
        config = SystemConfig.load()
        serializer = SystemConfigPublicSerializer(config)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[permissions.AllowAny])
    def commission_rates(self, request):
        """Get commission rate configuration"""
        config = SystemConfig.load()
        rates = {
            'level_1_rate': float(config.default_commission_level_1_rate),
            'level_2_rate': float(config.default_commission_level_2_rate),
            'level_3_rate': float(config.default_commission_level_3_rate),
            'level_4_rate': float(config.default_commission_level_4_rate) if config.default_commission_level_4_rate else None,
            'level_5_rate': float(config.default_commission_level_5_rate) if config.default_commission_level_5_rate else None,
            'max_levels': config.max_commission_levels,
            'minimum_payout': float(config.minimum_payout_amount),
            'payout_frequency': config.payout_frequency
        }
        return Response(rates)


@extend_schema(
    summary='Comprehensive API health check',
    description='''
    Check if the API is running and healthy.

    Returns comprehensive system status including database, Redis, Celery workers,
    disk space, and memory usage. This endpoint does not require authentication.

    **Use Cases:**
    - Monitor API availability
    - Load balancer health checks
    - DevOps monitoring tools
    - Verify deployment success

    **Response Status Codes:**
    - 200: All systems healthy
    - 503: One or more critical systems unhealthy
    ''',
    responses={
        200: OpenApiResponse(
            description='API is healthy',
            response={
                'type': 'object',
                'properties': {
                    'status': {'type': 'string', 'example': 'healthy'},
                    'timestamp': {'type': 'string', 'format': 'date-time'},
                    'checks': {'type': 'object'},
                }
            }
        ),
        503: OpenApiResponse(
            description='Service unavailable',
            response={
                'type': 'object',
                'properties': {
                    'status': {'type': 'string', 'example': 'unhealthy'},
                    'timestamp': {'type': 'string', 'format': 'date-time'},
                    'checks': {'type': 'object'},
                }
            }
        )
    },
    tags=['Core'],
)
@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def health_check(request):
    """
    Comprehensive health check endpoint for monitoring and load balancers.
    Returns 200 if all systems operational, 503 if any critical system down.
    """
    from django.conf import settings

    health_status = {
        'status': 'healthy',
        'timestamp': timezone.now().isoformat(),
        'checks': {}
    }

    all_healthy = True

    # Check 1: Database
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        health_status['checks']['database'] = {
            'status': 'healthy',
            'message': 'Database connection successful'
        }
    except Exception as e:
        health_status['checks']['database'] = {
            'status': 'unhealthy',
            'error': str(e)
        }
        all_healthy = False

    # Check 2: Redis
    try:
        from django.core.cache import cache
        cache.set('health_check', 'ok', 10)
        result = cache.get('health_check')
        assert result == 'ok'
        health_status['checks']['redis'] = {
            'status': 'healthy',
            'message': 'Redis connection successful'
        }
    except Exception as e:
        health_status['checks']['redis'] = {
            'status': 'unhealthy',
            'error': str(e)
        }
        all_healthy = False

    # Check 3: Celery Workers
    try:
        from celery import current_app as celery_app
        inspector = celery_app.control.inspect()
        stats = inspector.stats()
        if stats:
            active_workers = len(stats)
            health_status['checks']['celery_workers'] = {
                'status': 'healthy',
                'active_workers': active_workers
            }
        else:
            health_status['checks']['celery_workers'] = {
                'status': 'degraded',
                'message': 'No active workers found',
                'active_workers': 0
            }
            # Not critical, don't fail health check
    except Exception as e:
        health_status['checks']['celery_workers'] = {
            'status': 'unknown',
            'error': str(e)
        }

    # Check 4: Celery Beat (Scheduler)
    try:
        from django_celery_beat.models import PeriodicTask
        scheduled_tasks = PeriodicTask.objects.filter(enabled=True).count()
        health_status['checks']['celery_beat'] = {
            'status': 'healthy',
            'scheduled_tasks': scheduled_tasks
        }
    except Exception as e:
        health_status['checks']['celery_beat'] = {
            'status': 'unknown',
            'error': str(e)
        }

    # Check 5: Disk Space
    try:
        import shutil
        stat = shutil.disk_usage('/')
        free_gb = stat.free / (1024**3)
        total_gb = stat.total / (1024**3)
        percent_free = (stat.free / stat.total) * 100

        if percent_free < 10:
            disk_status = 'critical'
            all_healthy = False
        elif percent_free < 20:
            disk_status = 'warning'
        else:
            disk_status = 'healthy'

        health_status['checks']['disk_space'] = {
            'status': disk_status,
            'free_gb': round(free_gb, 2),
            'total_gb': round(total_gb, 2),
            'percent_free': round(percent_free, 2)
        }
    except Exception as e:
        health_status['checks']['disk_space'] = {
            'status': 'unknown',
            'error': str(e)
        }

    # Check 6: Memory Usage
    try:
        import psutil
        memory = psutil.virtual_memory()

        if memory.percent > 90:
            memory_status = 'critical'
        elif memory.percent > 80:
            memory_status = 'warning'
        else:
            memory_status = 'healthy'

        health_status['checks']['memory'] = {
            'status': memory_status,
            'percent_used': memory.percent,
            'available_gb': round(memory.available / (1024**3), 2)
        }
    except ImportError:
        health_status['checks']['memory'] = {
            'status': 'unknown',
            'message': 'psutil not installed'
        }
    except Exception as e:
        health_status['checks']['memory'] = {
            'status': 'unknown',
            'error': str(e)
        }

    # Overall status
    if not all_healthy:
        health_status['status'] = 'unhealthy'
        return Response(health_status, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    return Response(health_status, status=status.HTTP_200_OK)


@extend_schema(
    summary='Readiness check',
    description='''
    Readiness check for Kubernetes/load balancers.
    Returns 200 when application is ready to serve traffic.

    This is a lightweight check that only validates critical dependencies
    (database and cache) without extensive monitoring data.
    ''',
    responses={
        200: OpenApiResponse(
            description='Application is ready',
            response={'type': 'object', 'properties': {'status': {'type': 'string'}}}
        ),
        503: OpenApiResponse(
            description='Application not ready',
            response={'type': 'object', 'properties': {'status': {'type': 'string'}}}
        )
    },
    tags=['Core'],
)
@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def readiness_check(request):
    """
    Readiness check for Kubernetes/load balancers.
    Returns 200 when application is ready to serve traffic.
    """
    try:
        # Quick database check
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")

        # Quick cache check
        from django.core.cache import cache
        cache.set('readiness', 'ok', 5)

        return Response({'status': 'ready'}, status=status.HTTP_200_OK)
    except Exception as e:
        return Response({
            'status': 'not_ready',
            'error': str(e)
        }, status=status.HTTP_503_SERVICE_UNAVAILABLE)


@extend_schema(
    summary='Liveness check',
    description='''
    Liveness check for Kubernetes.
    Returns 200 if application process is alive.

    This is the most basic check - it simply confirms the application
    process is running and can handle requests.
    ''',
    responses={
        200: OpenApiResponse(
            description='Application is alive',
            response={'type': 'object', 'properties': {'status': {'type': 'string'}}}
        )
    },
    tags=['Core'],
)
@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def liveness_check(request):
    """
    Liveness check for Kubernetes.
    Returns 200 if application process is alive.
    """
    return Response({
        'status': 'alive',
        'timestamp': timezone.now().isoformat()
    }, status=status.HTTP_200_OK)
