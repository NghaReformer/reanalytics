"""
URL configuration for subscriptions app
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import SubscriptionViewSet

# Create router and register viewsets
router = DefaultRouter()
router.register(r'', SubscriptionViewSet, basename='subscription')

# URL patterns
urlpatterns = [
    path('', include(router.urls)),
]
