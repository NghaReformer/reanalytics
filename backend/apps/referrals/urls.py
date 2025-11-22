from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import ReferralClickViewSet, ReferralLinkPerformanceViewSet

router = DefaultRouter()
router.register(r'referrals', ReferralClickViewSet, basename='referralclick')
router.register(r'performance', ReferralLinkPerformanceViewSet, basename='referralperformance')

urlpatterns = router.urls
