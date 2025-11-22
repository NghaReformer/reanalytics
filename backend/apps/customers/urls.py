"""
URL configuration for customers app
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CustomerViewSet,
    CustomerLocationViewSet,
    CustomerSatisfactionViewSet
)

router = DefaultRouter()
router.register(r'customers', CustomerViewSet, basename='customer')
router.register(r'customer-locations', CustomerLocationViewSet, basename='customer-location')
router.register(r'customer-satisfaction', CustomerSatisfactionViewSet, basename='customer-satisfaction')

urlpatterns = router.urls
