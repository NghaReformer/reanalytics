"""
URL configuration for commissions app
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CommissionConfigGlobalViewSet,
    CommissionConfigAgentViewSet,
    CommissionViewSet,
    CommissionPaymentViewSet
)

router = DefaultRouter()
router.register(r'commission-config-global', CommissionConfigGlobalViewSet, basename='commission-config-global')
router.register(r'commission-config-agent', CommissionConfigAgentViewSet, basename='commission-config-agent')
router.register(r'commissions', CommissionViewSet, basename='commission')
router.register(r'commission-payments', CommissionPaymentViewSet, basename='commission-payment')

urlpatterns = router.urls
