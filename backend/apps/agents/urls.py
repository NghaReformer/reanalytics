"""
URL configuration for agents app
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AgentViewSet, AgentRelationshipViewSet

router = DefaultRouter()
router.register(r'agents', AgentViewSet, basename='agent')
router.register(r'agent-relationships', AgentRelationshipViewSet, basename='agent-relationship')

urlpatterns = router.urls
