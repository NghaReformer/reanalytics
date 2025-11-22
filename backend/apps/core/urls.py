"""
URL configuration for core app
"""

from django.urls import path
from .views import (
    SystemBrandingViewSet,
    SystemConfigViewSet,
    health_check,
    readiness_check,
    liveness_check,
)

urlpatterns = [
    # Health Check Endpoints
    path('health/', health_check, name='health-check'),
    path('ready/', readiness_check, name='readiness-check'),
    path('live/', liveness_check, name='liveness-check'),

    # System Branding
    path('branding/', SystemBrandingViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update'}), name='branding'),
    path('branding/public/', SystemBrandingViewSet.as_view({'get': 'public'}), name='branding-public'),

    # System Configuration
    path('config/', SystemConfigViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update'}), name='config'),
    path('config/public/', SystemConfigViewSet.as_view({'get': 'public'}), name='config-public'),
    path('config/commission-rates/', SystemConfigViewSet.as_view({'get': 'commission_rates'}), name='commission-rates'),
]
