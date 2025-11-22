"""
URL configuration for audit app.

Maps API endpoints to views.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.audit.views import (
    AuditLogViewSet,
    DataAccessLogViewSet,
    AuditAnalyticsViewSet,
)

app_name = 'audit'

router = DefaultRouter()
router.register(r'logs', AuditLogViewSet, basename='audit-log')
router.register(r'data-access', DataAccessLogViewSet, basename='data-access')
router.register(r'analytics', AuditAnalyticsViewSet, basename='analytics')

urlpatterns = [
    path('', include(router.urls)),
]
